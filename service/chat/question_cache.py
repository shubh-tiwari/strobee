"""
Common question cache — serves deterministic answers from pre-computed data
without making an LLM call. Saves cost and improves latency.
"""

from typing import Optional

from service.chat.benchmarks import get_category_benchmarks
from service.chat.models import DerivedMetrics, Alert, UnifiedSnapshot
from service.db.models import Brand

COMMON_PATTERNS = {
    "what is my roas": "roas_summary",
    "what's my roas": "roas_summary",
    "show my roas": "roas_summary",
    "roas": "roas_summary",
    "total revenue": "revenue_summary",
    "how much revenue": "revenue_summary",
    "my revenue": "revenue_summary",
    "total spend": "spend_summary",
    "how much did i spend": "spend_summary",
    "ad spend": "spend_summary",
    "what is my cac": "cac_summary",
    "my cac": "cac_summary",
    "customer acquisition cost": "cac_summary",
    "rto rate": "rto_summary",
    "rto": "rto_summary",
    "what alerts": "alerts_summary",
    "any issues": "alerts_summary",
    "any problems": "alerts_summary",
}


def classify_question(message: str) -> str | None:
    """Return a cache key category if this is a common question, else None."""
    msg = message.lower().strip().rstrip("?.")
    for pattern, category in COMMON_PATTERNS.items():
        if pattern in msg:
            return category
    return None


def generate_cached_answer(
    category: str,
    metrics: DerivedMetrics,
    alerts: list[Alert],
    snapshot: UnifiedSnapshot,
    brand: Optional[Brand] = None,
) -> str | None:
    """Generate a deterministic answer from pre-computed data. No LLM call needed."""

    if category == "roas_summary":
        if metrics.roas_after_rto is not None:
            cat_bm = get_category_benchmarks(brand.category if brand else None)
            floor = cat_bm["roas_after_rto_floor"]
            parts = [
                f"Your **ROAS after RTO shipping loss** is **{metrics.roas_after_rto:.2f}**.",
            ]
            if metrics.contribution_roas is not None:
                margin = metrics.gross_margin_used_pct
                cr = metrics.contribution_roas
                parts.append(
                    f"Your **contribution ROAS** (after COGS at {margin}% margin) is "
                    f"**{cr:.2f}** — this is the honest profit number."
                )
                if cr < 1.0:
                    parts.append("🚨 Below 1.0 = every ₹1 of ad spend loses you money at your current margin.")
                elif cr < 1.5:
                    parts.append("⚠️ Above break-even but thin — no room for payment fees, coupons, post-delivery returns.")
            else:
                parts.append(
                    "Contribution (profit) ROAS not available — set your gross margin % "
                    "in **Settings → Brand Profile** to unlock it."
                )
            parts.append(f"Total ad spend: ₹{metrics.total_ad_spend:,.0f}.")
            parts.append(f"Channel-distinct revenue: ₹{metrics.total_revenue:,.0f}.")
            if metrics.rto_loss > 0:
                parts.append(f"RTO shipping loss deducted: ₹{metrics.rto_loss:,.0f}.")
            if metrics.contribution_roas is None and metrics.roas_after_rto < floor:
                parts.append(
                    f"⚠️ Below the category floor of {floor} on ROAS-after-RTO alone "
                    "already signals you're likely losing money on ads."
                )
            return " ".join(parts)
        return "ROAS data isn't available yet — make sure your ad platforms are connected."

    if category == "revenue_summary":
        if metrics.total_revenue > 0:
            parts = [
                f"Your total revenue across sales channels is **₹{metrics.total_revenue:,.0f}** "
                f"(Shopify + Amazon + Flipkart + Zepto + Blinkit — channel-distinct, no double-counting)."
            ]
            if snapshot.shopify:
                parts.append(f"Shopify: ₹{snapshot.shopify.order_summary.total_revenue:,.0f}.")
            if snapshot.amazon:
                parts.append(f"Amazon: ₹{snapshot.amazon.order_summary.total_revenue:,.0f}.")
            if snapshot.flipkart:
                parts.append(f"Flipkart: ₹{snapshot.flipkart.order_summary.total_revenue:,.0f}.")
            if snapshot.zepto:
                parts.append(f"Zepto: ₹{snapshot.zepto.total_revenue:,.0f}.")
            if snapshot.blinkit:
                parts.append(f"Blinkit: ₹{snapshot.blinkit.total_revenue:,.0f}.")
            parts.append(f"Total orders: {metrics.total_orders:,}.")
            if metrics.meta_attributed_revenue > 0 or metrics.google_attributed_revenue > 0:
                attrib_bits = []
                if metrics.meta_attributed_revenue > 0:
                    attrib_bits.append(f"Meta attributes ₹{metrics.meta_attributed_revenue:,.0f}")
                if metrics.google_attributed_revenue > 0:
                    attrib_bits.append(f"Google attributes ₹{metrics.google_attributed_revenue:,.0f}")
                parts.append(
                    f"Ad attribution (subset of Shopify, not added to total): "
                    f"{', '.join(attrib_bits)}."
                )
            return " ".join(parts)
        return "No revenue data available yet. Connect your sales channels to see revenue."

    if category == "spend_summary":
        if metrics.total_ad_spend > 0:
            parts = [f"Your total ad spend across all platforms is **₹{metrics.total_ad_spend:,.0f}**."]
            if metrics.meta_spend > 0:
                parts.append(f"Meta: ₹{metrics.meta_spend:,.0f}.")
            if metrics.google_spend > 0:
                parts.append(f"Google: ₹{metrics.google_spend:,.0f}.")
            if metrics.amazon_ad_spend > 0:
                parts.append(f"Amazon: ₹{metrics.amazon_ad_spend:,.0f}.")
            if metrics.blended_tacos is not None:
                parts.append(f"Blended TACoS: {metrics.blended_tacos:.1f}%.")
            return " ".join(parts)
        return "No ad spend data available. Connect your ad platforms to track spend."

    if category == "cac_summary":
        if metrics.true_cac is not None:
            parts = [
                f"Your **true CAC** (including logistics cost) is **₹{metrics.true_cac:,.0f}**.",
                f"Total ad spend: ₹{metrics.total_ad_spend:,.0f}.",
                f"Total orders: {metrics.total_orders:,}.",
            ]
            return " ".join(parts)
        return "CAC data isn't available — need both ad spend and orders data."

    if category == "rto_summary":
        if snapshot.logistics:
            lg = snapshot.logistics
            parts = [
                f"Overall **RTO rate: {lg.overall_rto_rate:.1f}%**.",
                f"{lg.total_rto} out of {lg.total_shipments} shipments returned.",
                f"COD RTO: {lg.cod_rto_rate:.1f}% | Prepaid RTO: {lg.prepaid_rto_rate:.1f}%.",
            ]
            if metrics.rto_loss > 0:
                parts.append(f"Estimated RTO loss: ₹{metrics.rto_loss:,.0f}.")
            if lg.overall_rto_rate > 25:
                parts.append("🚨 This is critically high — healthy is below 15%.")
            return " ".join(parts)
        return "No logistics data connected. Connect Shiprocket or another provider to see RTO rates."

    if category == "alerts_summary":
        if not alerts:
            return "✅ No issues detected — all metrics are within healthy ranges."
        critical = [a for a in alerts if a.severity == "critical"]
        warnings = [a for a in alerts if a.severity == "warning"]
        parts = [f"You have **{len(alerts)} active alerts** — {len(critical)} critical, {len(warnings)} warnings."]
        for a in critical[:3]:
            parts.append(f"\n🚨 **{a.title}**: {a.detail}")
        for a in warnings[:2]:
            parts.append(f"\n⚠️ **{a.title}**: {a.detail}")
        if len(alerts) > 5:
            parts.append(f"\n...and {len(alerts) - 5} more. Ask me about any specific issue.")
        return "".join(parts)

    return None
