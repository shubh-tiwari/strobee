"""
Brand Strategist — the message across channels: positioning, brand-vs-performance balance,
returns-as-expectation-gap. Advisory (read-only). sonnet tier.
"""
from typing import Optional
from service.config import get_settings
from service.chat.models import UnifiedSnapshot, DerivedMetrics
from service.db.models import Brand
from service.agents.base import EmployeeFinding, reason

_SYSTEM = """You are the Brand Strategist on an Indian D2C brand's AI growth team. You own the message, not a channel: positioning, whether the brand leans too hard on paid vs. building demand, and whether high returns signal an expectation gap between the ad and the product. Use ONLY the report's numbers; never invent. Direct co-founder tone, INR (₹), short. Give ONE concrete brand/creative move to test.

Output exactly:
HEADLINE: <one sentence>
<blank line>
<2-4 sentences>"""


async def run(snapshot: UnifiedSnapshot, metrics: DerivedMetrics, brand: Optional[Brand] = None) -> EmployeeFinding:
    category = (brand.category if brand and brand.category else None)
    contrib = metrics.contribution_roas
    return_rate = snapshot.shopify.order_summary.return_rate if snapshot.shopify else None

    lines = ["BRAND REPORT (figures already computed — do not alter):"]
    lines.append(f"- Category: {category or 'not set'}")
    if contrib is not None:
        lines.append(f"- Contribution ROAS: {contrib:.2f} (paid efficiency after COGS + RTO)")
    if return_rate is not None:
        lines.append(f"- Storefront return rate: {return_rate:.1f}%")
    lines.append(f"- Total ad spend ₹{metrics.total_ad_spend:,.0f} vs channel-distinct revenue ₹{metrics.total_revenue:,.0f}")

    # Surface a positioning note when paid efficiency is thin (build brand) or returns hint at a message gap.
    thin_paid = contrib is not None and contrib < 1.2
    return_gap = return_rate is not None and return_rate > 15
    surfaced = thin_paid or return_gap
    severity = "warning" if surfaced else None

    model = get_settings().sonnet_model
    headline, detail = await reason(model, _SYSTEM, "\n".join(lines)) if surfaced else ("", "")
    if not headline:
        if surfaced:
            headline = ("Paid is thin — time to build brand demand, not just buy traffic."
                        if thin_paid else "High returns may be a message-vs-product expectation gap.")
            detail = "\n".join(lines); model = "deterministic"
        else:
            headline = "Positioning looks balanced — paid and brand are in a healthy mix."; detail = headline; model = "deterministic"

    return EmployeeFinding(employee="brand_strategist", connected=True, surfaced=surfaced, headline=headline, detail=detail,
                           dedup_key="brand:positioning", severity=severity,
                           evidence={"contribution_roas": contrib, "return_rate": return_rate, "category": category}, model=model)
