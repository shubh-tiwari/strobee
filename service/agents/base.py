"""
Shared types + helpers for the employee layer.

Every specialist employee exposes `async def run(snapshot, metrics, brand) -> EmployeeFinding`.
The Chief-of-Staff runs them, turns `surfaced` findings into founder tasks, and turns
`proposals` into approval-gated write tasks (see chief_of_staff + write_exec).
"""

from typing import Optional

from anthropic import AsyncAnthropic
from pydantic import BaseModel

from service.config import get_settings


class ProposedAction(BaseModel):
    """A write an employee wants to make — NEVER executed directly. It becomes an
    approval-gated task; the founder approves; write_exec runs it under the spend cap."""

    kind: str  # e.g. 'meta_pause_campaign' | 'meta_budget_shift'
    summary: str  # human-readable description shown on the approval card
    params: dict = {}  # structured params for the executor (campaign, amounts, …)
    est_daily_delta: float = 0.0  # ₹/day this action moves — checked against the cap


class EmployeeFinding(BaseModel):
    """The uniform output of a specialist employee."""

    employee: str  # 'media_buyer' | 'logistics' | 'attribution_analyst'
    connected: bool  # were the inputs this employee needs present?
    surfaced: bool  # should this become a task? (False = nothing worth flagging)
    headline: str
    detail: str
    dedup_key: str
    severity: Optional[str] = None  # critical | warning | info
    evidence: dict = {}
    proposals: list[ProposedAction] = []
    model: str = "deterministic"


def split_headline(text: str) -> tuple[str, str]:
    """Parse the 'HEADLINE: ...\\n\\n<detail>' format, tolerant of drift."""
    lines = text.splitlines()
    headline = ""
    body_start = 0
    for i, ln in enumerate(lines):
        if ln.strip():
            headline = ln.strip()
            body_start = i + 1
            break
    if headline.upper().startswith("HEADLINE:"):
        headline = headline.split(":", 1)[1].strip()
    finding = "\n".join(lines[body_start:]).strip()
    return headline, (finding or headline)


async def reason(model: str, system: str, brief: str) -> tuple[str, str]:
    """Run a focused reasoning pass. Returns ("", "") on failure so the caller can
    fall back to a deterministic headline/detail from its own report."""
    settings = get_settings()
    try:
        client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        resp = await client.messages.create(
            model=model,
            max_tokens=700,
            system=system,
            messages=[{"role": "user", "content": brief}],
        )
        text = "".join(
            getattr(b, "text", "") for b in resp.content if getattr(b, "type", None) == "text"
        ).strip()
        return split_headline(text)
    except Exception:
        return "", ""
