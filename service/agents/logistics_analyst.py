"""
Logistics & RTO — employee #3 (read-only).

Owns Shiprocket/ClickPost/etc.: RTO rate, COD-vs-prepaid RTO, worst courier. No write
proposals — a courier switch is a founder decision, surfaced as a founder task.

Routes to the sonnet-5 workhorse tier.
"""

from typing import Optional

from service.config import get_settings
from service.chat.models import UnifiedSnapshot, DerivedMetrics
from service.db.models import Brand
from service.agents.base import EmployeeFinding, reason

# Overall RTO thresholds (India D2C norms — warning ≥15%, critical ≥25%).
_RTO_WARN = 15.0
_RTO_CRIT = 25.0
_MIN_SHIPMENTS = 20  # a courier needs this many shipments before we judge it

_SYSTEM = """You are the Logistics & RTO analyst on an Indian D2C brand's AI growth team. Judge delivery health from the report: overall RTO, COD vs prepaid RTO, and courier performance. Use ONLY the numbers given; never invent. Direct co-founder tone, INR (₹), short. End with the single most important action (e.g. shift a lane off the worst courier, push prepaid in high-RTO regions).

Output exactly:
HEADLINE: <one sentence>
<blank line>
<2-5 sentences of detail>"""


async def run(
    snapshot: UnifiedSnapshot,
    metrics: DerivedMetrics,
    brand: Optional[Brand] = None,
) -> EmployeeFinding:
    lg = snapshot.logistics
    if lg is None:
        return EmployeeFinding(
            employee="logistics",
            connected=False,
            surfaced=False,
            headline="No logistics connected.",
            detail="Connect Shiprocket/ClickPost so the Logistics analyst can watch RTO and courier performance.",
            dedup_key="logistics:not_connected",
        )

    lines = ["LOGISTICS REPORT (figures already computed — do not alter):"]
    lines.append(f"- Overall RTO rate: {lg.overall_rto_rate:.1f}% on {lg.total_shipments:,} shipments")
    lines.append(f"- COD RTO {lg.cod_rto_rate:.1f}% vs prepaid RTO {lg.prepaid_rto_rate:.1f}%")
    lines.append(f"- Delivery rate {lg.overall_delivery_rate:.1f}%, avg {lg.avg_delivery_days:.1f} days")

    worst = None
    for p in lg.provider_breakdown or []:
        if p.total_shipments >= _MIN_SHIPMENTS:
            if worst is None or p.rto_rate > worst.rto_rate:
                worst = p
    if worst is not None:
        lines.append(
            f"- Worst courier: {worst.provider.value} — RTO {worst.rto_rate:.1f}% on "
            f"{worst.total_shipments} shipments, ₹{worst.avg_shipping_cost:.0f}/ship"
        )

    if lg.overall_rto_rate >= _RTO_CRIT:
        severity = "critical"
    elif lg.overall_rto_rate >= _RTO_WARN or (worst and worst.rto_rate >= _RTO_CRIT):
        severity = "warning"
    else:
        severity = None
    surfaced = severity is not None

    model = get_settings().sonnet_model
    headline, detail = await reason(model, _SYSTEM, "\n".join(lines)) if surfaced else ("", "")
    if not headline:
        if surfaced:
            headline = f"RTO is high at {lg.overall_rto_rate:.1f}% — eating margin on returns."
            detail = "\n".join(lines)
            model = "deterministic"
        else:
            headline = f"Delivery healthy — RTO {lg.overall_rto_rate:.1f}%, within norms."
            detail = headline
            model = "deterministic"

    return EmployeeFinding(
        employee="logistics",
        connected=True,
        surfaced=surfaced,
        headline=headline,
        detail=detail,
        dedup_key="logistics:rto",
        severity=severity,
        evidence={
            "overall_rto_rate": lg.overall_rto_rate,
            "cod_rto_rate": lg.cod_rto_rate,
            "worst_courier": worst.provider.value if worst else None,
        },
        model=model,
    )
