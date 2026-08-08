"""
Store & CRO — owns the Shopify storefront: returns, OOS-vs-advertised, pricing, AOV, growth.
Read-only findings (price changes stay a founder call). sonnet tier.
"""
from typing import Optional
from service.config import get_settings
from service.chat.models import UnifiedSnapshot, DerivedMetrics
from service.db.models import Brand
from service.agents.base import EmployeeFinding, reason

_RETURN_WARN = 15.0
_RETURN_CRIT = 25.0

_SYSTEM = """You are the Store & CRO specialist on an Indian D2C brand's AI growth team. You own the Shopify storefront: high-return SKUs, out-of-stock products, AOV, and revenue trend. Use ONLY the report's numbers; never invent. Direct co-founder tone, INR (₹), short. End with the single most important action.

Output exactly:
HEADLINE: <one sentence>
<blank line>
<2-5 sentences>"""


async def run(snapshot: UnifiedSnapshot, metrics: DerivedMetrics, brand: Optional[Brand] = None) -> EmployeeFinding:
    s = snapshot.shopify
    if s is None:
        return EmployeeFinding(employee="store_cro", connected=False, surfaced=False,
                               headline="No Shopify connected.", detail="Connect Shopify to let Store & CRO watch returns, stock and AOV.",
                               dedup_key="store:not_connected")
    o = s.order_summary
    hot_returns = [sku for sku in (s.top_skus or []) if getattr(sku, "return_rate", 0) > _RETURN_WARN]
    growth = getattr(o, "revenue_growth_pct", None)

    lines = ["STORE & CRO REPORT (figures already computed — do not alter):"]
    lines.append(f"- Revenue ₹{o.total_revenue:,.0f}, net ₹{o.net_revenue:,.0f}, {o.total_orders:,} orders, AOV ₹{o.avg_order_value:,.0f}")
    lines.append(f"- Return rate {o.return_rate:.1f}% ({o.returned_orders} orders)")
    if growth is not None:
        lines.append(f"- Revenue growth vs prev period: {growth:+.1f}%")
    lines.append(f"- Products: {s.active_products} active / {s.products_count} total")
    for sku in sorted(hot_returns, key=lambda x: x.return_rate, reverse=True)[:5]:
        lines.append(f"  • high returns: {sku.product_title} — {sku.return_rate:.1f}% on {sku.units_sold} units")

    worst_return = max((sku.return_rate for sku in hot_returns), default=0.0)
    surfaced = bool(hot_returns) or (growth is not None and growth < -10) or (s.active_products < s.products_count)
    severity = "critical" if worst_return >= _RETURN_CRIT or (growth is not None and growth < -25) else ("warning" if surfaced else None)

    model = get_settings().sonnet_model
    headline, detail = await reason(model, _SYSTEM, "\n".join(lines)) if surfaced else ("", "")
    if not headline:
        if surfaced:
            headline = (f"High returns on {len(hot_returns)} SKU(s) — check sizing/expectations."
                        if hot_returns else "Store needs a look — growth or stock is off.")
            detail = "\n".join(lines); model = "deterministic"
        else:
            headline = "Storefront healthy — returns and stock within range."; detail = headline; model = "deterministic"

    return EmployeeFinding(employee="store_cro", connected=True, surfaced=surfaced, headline=headline, detail=detail,
                           dedup_key="store:health", severity=severity,
                           evidence={"return_rate": o.return_rate, "aov": o.avg_order_value, "growth_pct": growth}, model=model)
