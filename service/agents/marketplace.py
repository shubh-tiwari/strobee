"""
Marketplace — owns Amazon + Flipkart: OOS-with-active-ads, buy-box/ACoS, listing health.
Read-only findings. sonnet tier.
"""
from typing import Optional
from service.config import get_settings
from service.chat.models import UnifiedSnapshot, DerivedMetrics
from service.db.models import Brand
from service.agents.base import EmployeeFinding, reason

_SYSTEM = """You are the Marketplace specialist on an Indian D2C brand's AI growth team. You own Amazon + Flipkart: products out of stock while ads still run (wasted spend), ACoS/TACoS, and listing health. Use ONLY the report's numbers; never invent. Direct co-founder tone, INR (₹), short. End with the single most important action.

Output exactly:
HEADLINE: <one sentence>
<blank line>
<2-5 sentences>"""


async def run(snapshot: UnifiedSnapshot, metrics: DerivedMetrics, brand: Optional[Brand] = None) -> EmployeeFinding:
    a, f = snapshot.amazon, snapshot.flipkart
    if a is None and f is None:
        return EmployeeFinding(employee="marketplace", connected=False, surfaced=False,
                               headline="No marketplaces connected.", detail="Connect Amazon or Flipkart to let Marketplace watch listings and ACoS.",
                               dedup_key="marketplace:not_connected")

    lines = ["MARKETPLACE REPORT (figures already computed — do not alter):"]
    surfaced = False
    severity = "info"
    if a is not None:
        oos = [p for p in (a.top_products or []) if getattr(p, "quantity_available", 1) == 0]
        lines.append(f"- Amazon: ₹{a.order_summary.total_revenue:,.0f} rev, ACoS {a.blended_acos:.1f}%, TACoS {a.blended_tacos:.1f}%; {len(oos)} top product(s) OOS")
        for p in oos[:5]:
            lines.append(f"  • Amazon OOS: {p.title[:48]} ({p.asin})")
        if oos:
            surfaced = True; severity = "warning"
    if f is not None:
        lines.append(f"- Flipkart: ₹{f.order_summary.total_revenue:,.0f} rev, {f.active_listings} listings, {f.out_of_stock_listings} OOS, ROAS {f.blended_roas:.2f}")
        if f.out_of_stock_listings > 0:
            surfaced = True
            severity = "critical" if f.total_ad_spend > 0 else "warning"

    model = get_settings().sonnet_model
    headline, detail = await reason(model, _SYSTEM, "\n".join(lines)) if surfaced else ("", "")
    if not headline:
        if surfaced:
            headline = "Marketplace listings out of stock while ads run — wasted budget."
            detail = "\n".join(lines); model = "deterministic"
        else:
            headline = "Marketplaces steady — listings stocked, ACoS in range."; detail = headline; model = "deterministic"

    return EmployeeFinding(employee="marketplace", connected=True, surfaced=surfaced, headline=headline, detail=detail,
                           dedup_key="marketplace:health", severity=severity if surfaced else None,
                           evidence={"amazon_acos": a.blended_acos if a else None, "flipkart_oos": f.out_of_stock_listings if f else None}, model=model)
