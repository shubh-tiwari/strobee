"""
Weekly report cron — checks hourly, sends reports on Monday 8 AM IST.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone
from zoneinfo import ZoneInfo

from service.database import SessionLocal
from service.db.crud import get_all_brands, get_latest_report
from service.db.models import WeeklyReport
from service.reports.generator import generate_weekly_report
from service.email.client import send_email
from service.plans import PLAN_LIMITS

logger = logging.getLogger("strobee.cron.reports")

REPORT_CHECK_INTERVAL = 3600  # Check every hour
IST = ZoneInfo("Asia/Kolkata")


async def run_report_loop():
    """Check hourly if weekly reports need to be sent."""
    logger.info("Report cron loop started")
    await asyncio.sleep(300)  # Wait 5 min after startup
    while True:
        try:
            await check_and_send_reports()
        except Exception as e:
            logger.error(f"Report cycle failed: {e}", exc_info=True)
        await asyncio.sleep(REPORT_CHECK_INTERVAL)


async def check_and_send_reports():
    """Send weekly reports every Monday between 8-9 AM IST."""
    now_ist = datetime.now(IST)

    # Only send on Mondays between 8-9 AM IST
    if now_ist.weekday() != 0 or now_ist.hour != 8:
        return

    logger.info("Monday 8 AM IST — starting weekly report generation")

    async with SessionLocal() as db:
        brands = await get_all_brands(db)

        for brand in brands:
            if not brand.report_enabled:
                continue

            brand_id = str(brand.id)
            plan = brand.plan or "expired"
            limits = PLAN_LIMITS.get(plan, PLAN_LIMITS["expired"])

            if not limits["reports_enabled"]:
                continue

            # Check if we already sent this week
            existing = await get_latest_report(db, brand_id)
            if existing and existing.created_at:
                existing_ist = existing.created_at.replace(tzinfo=timezone.utc).astimezone(IST)
                if (now_ist - existing_ist).days < 6:
                    continue

            try:
                prev_metrics = existing.report_data.get("metrics") if existing and existing.report_data else None
                result = await generate_weekly_report(brand_id, brand.name, db, prev_metrics)

                # Save to DB
                report = WeeklyReport(
                    brand_id=brand.id,
                    report_data=result["report_data"],
                    report_html=result["html"],
                    summary=result["summary"],
                    period_start=now_ist - timedelta(days=7),
                    period_end=now_ist,
                )
                db.add(report)

                # Send email
                recipients = [brand.email]
                if brand.report_emails:
                    recipients.extend(brand.report_emails)

                sent = await asyncio.to_thread(
                    send_email,
                    recipients,
                    f"Strobee Pulse — {now_ist.strftime('%b %d, %Y')}",
                    result["html"],
                )

                if sent:
                    report.sent_at = datetime.now(timezone.utc)

                await db.commit()
                logger.info(f"Weekly report sent for brand {brand_id} ({brand.name})")

            except Exception as e:
                logger.error(f"Report generation failed for brand {brand_id}: {e}")

            await asyncio.sleep(5)  # Space out per brand
