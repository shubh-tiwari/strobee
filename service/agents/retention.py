"""
Retention — owns repeat purchase + LTV (read from Shopify customer data; email/WhatsApp
flows are the lever). Read-only findings. sonnet tier.
"""
from typing import Optional
from service.config import get_settings
from service.chat.models import UnifiedSnapshot, DerivedMetrics
from service.db.models import Brand
from service.agents.base import EmployeeFinding, reason

_REPEAT_FLOOR = 20.0  # % — below this, retention is leaking

_SYSTEM = """You are the Retention specialist on an Indian D2C brand's AI growth team. You own repeat rate, win-back, and LTV — the profit that comes without ad spend. Use ONLY the report's numbers; never invent. Direct co-founder tone, INR (₹), short. End with the single most important action (a win-back flow, a subscription nudge, a post-purchase sequence).

Output exactly:
HEADLINE: <one sentence>
<blank line>
<2-5 sentences>"""


async def run(snapshot: UnifiedSnapshot, metrics: DerivedMetrics, brand: Optional[Brand] = None) -> EmployeeFinding:
    s = snapshot.shopify
    cs = getattr(s, "customer_summary", None) if s else None
    if cs is None:
        return EmployeeFinding(employee="retention", connected=False, surfaced=False,
                               headline="No customer data yet.", detail="Connect Shopify (with customer read) so Retention can watch repeat rate + LTV.",
                               dedup_key="retention:not_connected")

    lines = ["RETENTION REPORT (figures already computed — do not alter):"]
    lines.append(f"- {cs.total_customers} customers — {cs.new_customers} new, {cs.returning_customers} returning")
    lines.append(f"- Repeat rate {cs.repeat_rate:.1f}% · avg LTV ₹{cs.avg_lifetime_value:,.0f}")

    surfaced = cs.repeat_rate < _REPEAT_FLOOR
    severity = "warning" if surfaced else None

    model = get_settings().sonnet_model
    headline, detail = await reason(model, _SYSTEM, "\n".join(lines)) if surfaced else ("", "")
    if not headline:
        if surfaced:
            headline = f"Repeat rate is only {cs.repeat_rate:.0f}% — you're renting customers, not keeping them."
            detail = "\n".join(lines); model = "deterministic"
        else:
            headline = f"Retention healthy — {cs.repeat_rate:.0f}% repeat rate."; detail = headline; model = "deterministic"

    return EmployeeFinding(employee="retention", connected=True, surfaced=surfaced, headline=headline, detail=detail,
                           dedup_key="retention:health", severity=severity,
                           evidence={"repeat_rate": cs.repeat_rate, "avg_ltv": cs.avg_lifetime_value}, model=model)
