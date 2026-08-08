"""
Write executor — the single place an approved agent action touches (or will touch)
an external platform.

Two guardrails, in order:
  1. Per-brand daily spend cap — a hard gate on how much an action may move.
  2. WRITES_ENABLED master switch — OFF until Meta/Google write scopes clear app
     review (see the app-review punch list). While OFF, execution is a DRY RUN:
     the cap check, approval, and audit all run for real, but the vendor mutation
     is not performed. The real API call slots in at the marked seam with no other
     change to the approval flow.

This keeps the full governance path testable today without risking real ad money.
"""

from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from service.db.models import Brand

# MASTER SWITCH. Flip to True (and implement the seams below) only once the Meta/Google
# write scopes are granted and the ad-spend cap has been validated on a real account.
WRITES_ENABLED = False

# Default cap on the ₹/day an autonomous action may move. Deliberately conservative.
DEFAULT_DAILY_SPEND_CAP = 2000.0


class ExecResult(BaseModel):
    ok: bool
    executed: bool  # did a real vendor mutation actually happen?
    message: str


def get_spend_cap(brand: Brand) -> float:
    """Per-brand daily spend cap. Constant for now; future: read a brand override."""
    return DEFAULT_DAILY_SPEND_CAP


async def execute_action(db: AsyncSession, brand: Brand, action: dict) -> ExecResult:
    """Run an approved ProposedAction (as a dict from the task payload)."""
    kind = action.get("kind", "unknown")
    delta = abs(float(action.get("est_daily_delta", 0.0)))
    cap = get_spend_cap(brand)

    if delta > cap:
        return ExecResult(
            ok=False,
            executed=False,
            message=f"Blocked: action moves ₹{delta:,.0f}/day, over the ₹{cap:,.0f}/day cap. Do this manually.",
        )

    if not WRITES_ENABLED:
        # Governance + cap + audit all ran; the vendor mutation is intentionally skipped.
        return ExecResult(
            ok=True,
            executed=False,
            message=f"Dry-run (writes disabled): '{kind}' approved and recorded, not sent to the platform.",
        )

    # ── SEAM: real vendor mutation goes here once WRITES_ENABLED is True ──────────
    # if kind == "meta_pause_campaign":
    #     await meta_client.pause_campaign(brand, action["params"]["campaign_id"])
    # elif kind == "meta_budget_shift":
    #     ...
    # Requires: write-scoped OAuth token + resolving campaign_name → campaign_id.
    return ExecResult(
        ok=False,
        executed=False,
        message=f"'{kind}' not implemented for live execution yet.",
    )
