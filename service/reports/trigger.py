"""
On-demand report generation — used by two triggers that complement the weekly
cron in service/cron/reports.py:

1. **Welcome report** — fires automatically when a newly-signed-up brand crosses
   the "enough integrations to be meaningful" threshold (2+ connected). Without
   this, a user signing up on Tuesday waits 6 days for the Monday cron to fire —
   bleeding out most of the 14-day trial window before seeing value.

2. **Manual "generate now"** — button on the dashboard / settings. Useful after
   connecting a new platform, completing brand profile, or just wanting a fresh
   pulse. Rate-limited to one per 6 hours so users can't hammer the LLM.

Both end up calling `run_and_send_report(brand_id)` which handles the full
generate → save → email pipeline against its own DB session. Owning the session
matters because the welcome trigger fires as an `asyncio.create_task` from the
integration-connect response (which closes its own session immediately after).
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone

from sqlalchemy.ext.asyncio import AsyncSession

from service.cache import get_redis
from service.database import SessionLocal
from service.db.crud import (
    get_active_integrations,
    get_brand_by_id,
    get_latest_report,
)
from service.db.models import WeeklyReport
from service.email.client import send_email
from service.plans import PLAN_LIMITS, resolve_plan
from service.reports.generator import generate_weekly_report

logger = logging.getLogger("strobee.reports.trigger")

# Minimum connections before a welcome report is meaningful. With only Shopify
# the report is a sales summary; the product's moat is cross-channel reasoning,
# which needs at least one ad channel in addition to the store.
MIN_INTEGRATIONS_FOR_WELCOME = 2

# Rate-limit window for the manual "generate now" endpoint.
MANUAL_REPORT_COOLDOWN_SECONDS = 6 * 3600
MANUAL_REPORT_COOLDOWN_KEY = "report_gen_cooldown:{brand_id}"


async def run_and_send_report(brand_id: str) -> dict:
    """
    Full report pipeline with its own DB session. Returns a small dict that
    tells the caller what happened. Safe to call from:
      - a FastAPI request handler (awaited directly)
      - an asyncio background task (fire-and-forget via create_task)
    """
    async with SessionLocal() as db:
        brand = await get_brand_by_id(db, brand_id)
        if not brand:
            return {"status": "skipped", "reason": "brand_not_found"}

        # Plan gating — same rule as the weekly cron. Expired users don't get
        # on-demand reports either.
        plan = resolve_plan(brand.plan)
        limits = PLAN_LIMITS.get(plan, PLAN_LIMITS["expired"])
        if not limits["reports_enabled"]:
            return {"status": "skipped", "reason": "plan_disabled", "plan": plan}

        # Respect per-brand report toggle (can be off from Settings UI).
        if not brand.report_enabled:
            return {"status": "skipped", "reason": "report_disabled"}

        # Carry WoW comparison from the prior report if one exists.
        prev = await get_latest_report(db, brand_id)
        prev_metrics = prev.report_data.get("metrics") if prev and prev.report_data else None

        result = await generate_weekly_report(brand_id, brand.name, db, prev_metrics)

        now = datetime.now(timezone.utc)
        report = WeeklyReport(
            brand_id=brand.id,
            report_data=result["report_data"],
            report_html=result["html"],
            summary=result["summary"],
            period_start=now - timedelta(days=7),
            period_end=now,
        )
        db.add(report)

        recipients = [brand.email]
        if brand.report_emails:
            recipients.extend(brand.report_emails)

        sent = False
        try:
            sent = await asyncio.to_thread(
                send_email,
                recipients,
                f"Strobee Pulse — {now.strftime('%b %d, %Y')}",
                result["html"],
            )
        except Exception as e:
            logger.warning(f"send_email failed for brand {brand_id}: {e}")

        if sent:
            report.sent_at = now

        await db.commit()
        return {
            "status": "sent" if sent else "saved",
            "report_id": str(report.id),
            "recipients": recipients,
        }


async def maybe_fire_welcome_report(db: AsyncSession, brand_id: str) -> None:
    """
    Check post-integration-connect: if the brand now has >=2 active integrations
    and has never had a report, spawn a background task to generate + email
    their welcome report. Fully non-blocking — the integration-connect response
    returns immediately.

    Safe to call redundantly — the `get_latest_report` check prevents duplicates.
    """
    integrations = await get_active_integrations(db, brand_id)
    if len(integrations) < MIN_INTEGRATIONS_FOR_WELCOME:
        return

    existing = await get_latest_report(db, brand_id)
    if existing is not None:
        return  # Welcome already sent (or weekly cron already fired once)

    logger.info(
        f"Welcome report trigger: brand {brand_id} has {len(integrations)} "
        f"integrations connected, firing background task"
    )
    # Fire-and-forget. run_and_send_report owns its own session.
    asyncio.create_task(_welcome_task(brand_id))


async def _welcome_task(brand_id: str) -> None:
    """Wrapper that logs failures so a background crash doesn't go silent."""
    try:
        result = await run_and_send_report(brand_id)
        logger.info(f"Welcome report for brand {brand_id}: {result}")
    except Exception as e:
        logger.error(f"Welcome report failed for brand {brand_id}: {e}", exc_info=True)


async def check_manual_cooldown(brand_id: str) -> int | None:
    """
    Return remaining cooldown seconds if the brand is rate-limited, else None.
    """
    r = await get_redis()
    ttl = await r.ttl(MANUAL_REPORT_COOLDOWN_KEY.format(brand_id=brand_id))
    if ttl > 0:
        return ttl
    return None


async def mark_manual_generated(brand_id: str) -> None:
    """Set the rate-limit key after a successful manual generation."""
    r = await get_redis()
    await r.set(
        MANUAL_REPORT_COOLDOWN_KEY.format(brand_id=brand_id),
        "1",
        ex=MANUAL_REPORT_COOLDOWN_SECONDS,
    )
