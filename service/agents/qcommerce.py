"""
Q-commerce — owns Blinkit + Zepto: dark-store availability, fill rate, ad efficiency.
Read-only findings (data comes from uploaded CSVs). sonnet tier.
"""
from typing import Optional
from service.config import get_settings
from service.chat.models import UnifiedSnapshot, DerivedMetrics
from service.db.models import Brand
from service.agents.base import EmployeeFinding, reason

_LOW_INVENTORY_DAYS = 2
_FILL_WARN = 90.0
_FILL_CRIT = 80.0

_SYSTEM = """You are the Q-commerce specialist on an Indian D2C brand's AI growth team. You own Blinkit + Zepto: dark-store availability, fill rate, and ad efficiency. On quick-commerce, a stockout = lost dark-store placement = lost sales. Use ONLY the report's numbers; never invent. Direct co-founder tone, INR (₹), short. End with the single most important action.

Output exactly:
HEADLINE: <one sentence>
<blank line>
<2-5 sentences>"""


async def run(snapshot: UnifiedSnapshot, metrics: DerivedMetrics, brand: Optional[Brand] = None) -> EmployeeFinding:
    b, z = snapshot.blinkit, snapshot.zepto
    if b is None and z is None:
        return EmployeeFinding(employee="qcommerce", connected=False, surfaced=False,
                               headline="No q-commerce connected.", detail="Upload Blinkit/Zepto reports so Q-commerce can watch availability.",
                               dedup_key="qcommerce:not_connected")

    lines = ["Q-COMMERCE REPORT (figures already computed — do not alter):"]
    surfaced = False
    severity = "info"
    for name, d in (("Blinkit", b), ("Zepto", z)):
        if d is None:
            continue
        fill = getattr(d, "fill_rate", None)
        lines.append(f"- {name}: ₹{d.total_revenue:,.0f} rev, {d.total_orders:,} orders, ROAS {d.blended_roas:.2f}" + (f", fill {fill:.0f}%" if fill is not None else ""))
        low = [p for p in (getattr(d, "products", None) or []) if getattr(p, "inventory_days", None) is not None and p.inventory_days <= _LOW_INVENTORY_DAYS]
        for p in low[:5]:
            lines.append(f"  • {name} low stock: {p.product_name} — {p.inventory_days}d left")
        if low:
            surfaced = True; severity = "warning"
        if fill is not None and fill < _FILL_WARN:
            surfaced = True
            severity = "critical" if fill < _FILL_CRIT else severity if severity == "critical" else "warning"

    model = get_settings().sonnet_model
    headline, detail = await reason(model, _SYSTEM, "\n".join(lines)) if surfaced else ("", "")
    if not headline:
        if surfaced:
            headline = "Q-commerce stock is thin — you're about to lose dark-store placement."
            detail = "\n".join(lines); model = "deterministic"
        else:
            headline = "Q-commerce healthy — stocked and filling."; detail = headline; model = "deterministic"

    return EmployeeFinding(employee="qcommerce", connected=True, surfaced=surfaced, headline=headline, detail=detail,
                           dedup_key="qcommerce:health", severity=severity if surfaced else None,
                           evidence={"blinkit_fill": getattr(b, "fill_rate", None) if b else None}, model=model)
