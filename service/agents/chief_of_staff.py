"""
Chief-of-Staff synthesizer.

Runs the specialist employees, then turns their findings + the existing alert engine
into one tracked to-do list (`tasks`) and one daily standup. Write *proposals* from
employees become approval-gated tasks (cap-checked); everything else becomes a founder
task. Runs on the 6h heartbeat for paying brands, and on demand from the API.

v1 synthesis is DETERMINISTIC — the only LLM calls in the loop are the employees' own
reasoning passes. It graduates to an LLM synthesizer once employees produce overlapping
or conflicting findings that need arbitration.
"""

import json
import re
from datetime import datetime, timezone
from typing import Optional

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from service.cache import get_redis
from service.chat.models import UnifiedSnapshot, DerivedMetrics, Alert
from service.db.models import Brand
from service.agents import (
    attribution, media_buyer, logistics_analyst,
    store_cro, marketplace, qcommerce, retention, brand_strategist,
)
from service.agents.write_exec import get_spend_cap
from service.agents.store import upsert_task, close_stale_tasks, list_tasks, log_audit

# The employee roster the CoS runs each standup. Each is `run(snapshot, metrics, brand)`.
EMPLOYEES = [
    attribution.run,
    media_buyer.run,
    logistics_analyst.run,
    store_cro.run,
    marketplace.run,
    qcommerce.run,
    retention.run,
    brand_strategist.run,
]

_SEV_RANK = {"critical": 0, "warning": 1, "info": 2}
_SEV_BADGE = {"critical": "🚨", "warning": "⚠️", "info": "💡"}
_STANDUP_TTL_SECONDS = 7 * 3600


class Standup(BaseModel):
    headline: str
    summary: str
    open_task_count: int
    critical_count: int
    pending_approvals: int = 0
    attribution_headline: Optional[str] = None
    generated_at: str


def _slug(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", (text or "").lower()).strip("-")[:80] or "item"


def _clean(text: str) -> str:
    """Strip internal LLM-brief scaffolding so a deterministic fallback never leaks
    prompt text (e.g. 'X REPORT (figures already computed — do not alter):') to the UI."""
    if not text:
        return text
    kept = [ln for ln in text.splitlines() if "do not alter" not in ln.lower()]
    return "\n".join(kept).strip()


def _sev_rank(task) -> int:
    return _SEV_RANK.get(task.severity or "", 3)


async def run_standup(
    db: AsyncSession,
    brand: Brand,
    snapshot: UnifiedSnapshot,
    metrics: DerivedMetrics,
    alerts: list[Alert],
) -> Standup:
    """Synthesize employee findings + alerts into tasks + a standup. Commits once."""
    brand_id = str(brand.id)
    cap = get_spend_cap(brand)

    # 1. Run every employee, isolated (one failing must not sink the standup).
    findings = []
    for run_fn in EMPLOYEES:
        try:
            findings.append(await run_fn(snapshot, metrics, brand))
        except Exception:
            continue

    # 2. Build task specs: alerts, then employee findings, then write proposals.
    specs: list[dict] = []
    for a in alerts:
        specs.append(
            {
                "dedup_key": f"alert:{a.category}:{_slug(a.title)}",
                "title": a.title,
                "detail": f"{a.detail}\n→ Action: {a.action}",
                "owner": "founder",
                "created_by": "alert_engine",
                "severity": a.severity,
                "evidence": {"category": a.category},
            }
        )

    attr_headline = None
    for f in findings:
        if f.employee == "attribution_analyst" and f.connected:
            attr_headline = f.headline
        if f.surfaced:
            specs.append(
                {
                    "dedup_key": f.dedup_key,
                    "title": f.headline,
                    "detail": _clean(f.detail),
                    "owner": "founder",
                    "created_by": f.employee,
                    "severity": f.severity,
                    "evidence": f.evidence,
                }
            )
        for p in f.proposals:
            if abs(p.est_daily_delta) <= cap:
                specs.append(
                    {
                        "dedup_key": f"action:{f.employee}:{_slug(p.summary)}",
                        "title": f"Approve: {p.summary}",
                        "detail": (
                            f"{p.summary}\nEstimated impact: ₹{p.est_daily_delta:,.0f}/day. "
                            f"Approve to let the {f.employee.replace('_', ' ')} act "
                            f"(within the ₹{cap:,.0f}/day cap)."
                        ),
                        "owner": "approval",
                        "created_by": f.employee,
                        "status": "waiting_approval",
                        "severity": "warning",
                        "payload": p.model_dump(),
                    }
                )
            else:
                specs.append(
                    {
                        "dedup_key": f"manual:{f.employee}:{_slug(p.summary)}",
                        "title": f"Manual (exceeds ₹{cap:,.0f}/day cap): {p.summary}",
                        "detail": (
                            f"{p.summary}\nThis moves ₹{p.est_daily_delta:,.0f}/day, above the "
                            f"autonomous cap — do it yourself in the ad platform."
                        ),
                        "owner": "founder",
                        "created_by": f.employee,
                        "severity": "warning",
                        "payload": p.model_dump(),
                    }
                )

    # 3. Persist: upsert every spec, auto-close engine tasks whose condition cleared.
    for spec in specs:
        await upsert_task(db, brand_id, **spec)
    active_keys = {s["dedup_key"] for s in specs}
    closed = await close_stale_tasks(db, brand_id, active_keys)

    await log_audit(
        db,
        brand_id,
        actor="chief_of_staff",
        action="synthesize",
        detail={
            "specs": len(specs),
            "closed": closed,
            "employees": [f.employee for f in findings],
        },
    )
    await db.commit()

    # 4. Build the standup from the now-current open board.
    open_tasks = await list_tasks(db, brand_id, include_closed=False)
    open_tasks.sort(key=_sev_rank)
    crit = sum(1 for t in open_tasks if t.severity == "critical")
    approvals = sum(1 for t in open_tasks if t.owner == "approval")

    lines: list[str] = []
    count_line = f"{len(open_tasks)} open item{'s' if len(open_tasks) != 1 else ''}"
    if crit:
        count_line += f" — {crit} critical"
    lines.append(count_line + ".")
    if approvals:
        lines.append(f"{approvals} action{'s' if approvals != 1 else ''} awaiting your approval.")
    if attr_headline:
        lines.append(f"Attribution — {attr_headline}")
    # The actionable list lives in the "What needs you" board below — the briefing
    # stays a short synthesis and does NOT re-list every task (avoids duplication).

    headline = open_tasks[0].title if open_tasks else "All clear — no open items."
    standup = Standup(
        headline=headline,
        summary="\n".join(lines),
        open_task_count=len(open_tasks),
        critical_count=crit,
        pending_approvals=approvals,
        attribution_headline=attr_headline,
        generated_at=datetime.now(timezone.utc).isoformat(),
    )

    # 5. Cache the standup so the frontend/chat can read it without recomputing.
    try:
        rds = await get_redis()
        await rds.set(
            f"standup:{brand_id}", json.dumps(standup.model_dump()), ex=_STANDUP_TTL_SECONDS
        )
    except Exception:
        pass  # best-effort; the tasks are already committed

    return standup
