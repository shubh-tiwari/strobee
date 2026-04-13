"""
Cross-channel derived metric computations.
All functions are pure (no I/O) — they take a UnifiedSnapshot and return DerivedMetrics.
"""

from typing import Optional

from service.chat.models import (
    UnifiedSnapshot,
    DerivedMetrics,
    CityProfitability,
    ProviderScore,
)
from service.chat.cities import canonical_city
from service.db.models import Brand


def compute_derived_metrics(
    snapshot: UnifiedSnapshot,
    brand: Optional[Brand] = None,
) -> DerivedMetrics:
    """
    Compute all cross-channel metrics from a unified snapshot.

    When `brand.gross_margin_pct` is set, also computes contribution_roas —
    the honest "am I making money per ad rupee" number. When margin is unset,
    contribution_roas is None and the caller should surface that as "set margin
    in settings to unlock profit ROAS."
    """

    # ── Aggregate ad spend across all platforms ──────────────────────────
    meta_spend = snapshot.meta.spend if snapshot.meta else 0
    google_spend = snapshot.google.total_spend if snapshot.google else 0
    amazon_ad_spend = snapshot.amazon.total_ad_spend if snapshot.amazon else 0
    flipkart_ad_spend = snapshot.flipkart.total_ad_spend if snapshot.flipkart else 0
    zepto_ad_spend = snapshot.zepto.total_ad_spend if snapshot.zepto else 0
    blinkit_ad_spend = snapshot.blinkit.total_ad_spend if snapshot.blinkit else 0

    total_ad_spend = (
        meta_spend + google_spend + amazon_ad_spend
        + flipkart_ad_spend + zepto_ad_spend + blinkit_ad_spend
    )

    # ── Aggregate revenue across CHANNEL-DISTINCT platforms ──────────────
    # Meta/Google report *attributed* revenue for orders that ultimately land on
    # Shopify (or Amazon/Flipkart for marketplace ads). Adding them to total_revenue
    # double-counts. Only sum sources that represent independent sales channels.
    revenues = []
    if snapshot.shopify:
        revenues.append(snapshot.shopify.order_summary.net_revenue)
    if snapshot.amazon:
        revenues.append(snapshot.amazon.order_summary.total_revenue)
    if snapshot.flipkart:
        revenues.append(snapshot.flipkart.order_summary.total_revenue)
    if snapshot.zepto:
        revenues.append(snapshot.zepto.total_revenue)
    if snapshot.blinkit:
        revenues.append(snapshot.blinkit.total_revenue)
    total_revenue = sum(revenues)

    # ── Meta / Google attributed revenue (kept separate, not summed in) ──
    meta_attributed_revenue = snapshot.meta.total_purchase_value if snapshot.meta else 0
    google_attributed_revenue = snapshot.google.total_conversions_value if snapshot.google else 0

    # ── Aggregate orders across CHANNEL-DISTINCT platforms ───────────────
    orders = []
    if snapshot.shopify:
        orders.append(snapshot.shopify.order_summary.total_orders)
    if snapshot.amazon:
        orders.append(snapshot.amazon.order_summary.total_orders)
    if snapshot.flipkart:
        orders.append(snapshot.flipkart.order_summary.total_orders)
    if snapshot.zepto:
        orders.append(snapshot.zepto.total_orders)
    if snapshot.blinkit:
        orders.append(snapshot.blinkit.total_orders)
    total_orders = sum(orders)

    # Meta/Google attributed orders (subset of Shopify — NOT added to total_orders)
    meta_attributed_orders = snapshot.meta.total_purchases if snapshot.meta else 0
    google_attributed_orders = int(snapshot.google.total_conversions) if snapshot.google else 0

    # ── Sanity check: Meta attributing more revenue than Shopify recorded? ─
    # Ignore when Shopify isn't connected — nothing to compare against.
    meta_over_attribution = False
    if snapshot.shopify and snapshot.meta:
        shop_rev = snapshot.shopify.order_summary.net_revenue
        if shop_rev > 0 and meta_attributed_revenue > shop_rev * 1.2:
            meta_over_attribution = True

    # ── RTO loss calculation ─────────────────────────────────────────────
    rto_loss = 0.0
    total_shipping_cost = 0.0
    if snapshot.logistics:
        avg_ship = snapshot.logistics.avg_shipping_cost
        # Forward + return shipping for each RTO
        rto_loss = snapshot.logistics.total_rto * avg_ship * 2
        total_shipping_cost = snapshot.logistics.total_shipping_cost

    # ── ROAS after RTO shipping loss ─────────────────────────────────────
    # Note: not contribution-margin ROAS. Does not account for COGS, payment fees,
    # coupons, or post-delivery returns. See contribution_roas below for the
    # profitability-grade number (requires brand.gross_margin_pct).
    roas_after_rto = None
    if total_ad_spend > 0:
        roas_after_rto = round((total_revenue - rto_loss) / total_ad_spend, 2)

    # ── Contribution-margin ROAS (the honest profit metric) ──────────────
    # Requires the brand's self-reported gross margin. Without margin, we'd be
    # guessing — and a wrong number here is worse than no number.
    contribution_roas = None
    gross_margin_used_pct = None
    if (
        brand is not None
        and brand.gross_margin_pct is not None
        and total_ad_spend > 0
    ):
        gross_margin_used_pct = brand.gross_margin_pct
        gross_profit = (total_revenue - rto_loss) * (gross_margin_used_pct / 100.0)
        contribution_roas = round(gross_profit / total_ad_spend, 2)

    # ── True CAC (including logistics) ───────────────────────────────────
    true_cac = None
    if total_orders > 0:
        true_cac = round((total_ad_spend + total_shipping_cost) / total_orders, 2)

    # ── Blended TACoS ────────────────────────────────────────────────────
    blended_tacos = None
    if total_revenue > 0:
        blended_tacos = round((total_ad_spend / total_revenue) * 100, 2)

    # ── COD profitability impact ─────────────────────────────────────────
    # Extra shipping cost burned on COD RTOs vs what you'd lose if those same
    # orders were prepaid. Compute per-provider to pick up per-provider RTO
    # variance correctly (the old version used the global rate, which is
    # algebraically equivalent only if the rate is exactly shipment-weighted).
    cod_impact = None
    if snapshot.logistics:
        lg = snapshot.logistics
        avg_ship = lg.avg_shipping_cost
        cod_rto_count = 0.0
        prepaid_rto_count = 0.0
        for p in lg.provider_breakdown:
            cod_rto_count += p.cod_shipments * (p.cod_rto_rate / 100)
            prepaid_rto_count += p.prepaid_shipments * (p.prepaid_rto_rate / 100)
        # Forward + return shipping per RTO
        cod_impact = round((cod_rto_count - prepaid_rto_count) * avg_ship * 2, 2)

    # ── Provider efficiency scoring ──────────────────────────────────────
    provider_scores = _compute_provider_scores(snapshot)

    # ── City-level profitability ─────────────────────────────────────────
    city_prof = _compute_city_profitability(snapshot)

    return DerivedMetrics(
        total_ad_spend=round(total_ad_spend, 2),
        total_revenue=round(total_revenue, 2),
        total_orders=total_orders,
        roas_after_rto=roas_after_rto,
        contribution_roas=contribution_roas,
        gross_margin_used_pct=gross_margin_used_pct,
        true_cac=true_cac,
        blended_tacos=blended_tacos,
        rto_loss=round(rto_loss, 2),
        cod_profitability_impact=cod_impact,
        city_profitability=city_prof,
        provider_efficiency=provider_scores,
        meta_spend=round(meta_spend, 2),
        google_spend=round(google_spend, 2),
        amazon_ad_spend=round(amazon_ad_spend, 2),
        flipkart_ad_spend=round(flipkart_ad_spend, 2),
        zepto_ad_spend=round(zepto_ad_spend, 2),
        blinkit_ad_spend=round(blinkit_ad_spend, 2),
        meta_attributed_revenue=round(meta_attributed_revenue, 2),
        meta_attributed_orders=meta_attributed_orders,
        google_attributed_revenue=round(google_attributed_revenue, 2),
        google_attributed_orders=google_attributed_orders,
        meta_over_attribution_warning=meta_over_attribution,
    )


def _compute_provider_scores(snapshot: UnifiedSnapshot) -> list[ProviderScore]:
    """Score each logistics provider on a 0-100 scale."""
    if not snapshot.logistics:
        return []

    scores = []
    for p in snapshot.logistics.provider_breakdown:
        # Min-sample gate: per-provider scoring is noise below 20 shipments.
        # Scoring only gates here — downstream _underperforming_courier_alerts
        # iterates metrics.provider_efficiency so it inherits the filter for free.
        if p.total_shipments < 20:
            continue

        # Speed score: 2 days = 100, each extra day loses 20 points
        speed_score = max(0, 100 - (p.avg_delivery_days - 2) * 20)

        # Cost score: normalize inversely (lower cost = higher score)
        # Assume ₹40 = best (100), ₹120 = worst (0)
        cost_score = max(0, min(100, (120 - p.avg_shipping_cost) / 0.8))

        score = (
            p.delivery_rate * 0.4
            + (100 - p.rto_rate) * 0.3
            + speed_score * 0.2
            + cost_score * 0.1
        )
        score = round(score, 1)

        if score >= 75:
            rec = "keep"
        elif score >= 55:
            rec = "reduce"
        else:
            rec = "switch"

        scores.append(ProviderScore(
            provider=p.provider.value,
            score=score,
            delivery_rate=p.delivery_rate,
            rto_rate=p.rto_rate,
            avg_delivery_days=p.avg_delivery_days,
            avg_cost=p.avg_shipping_cost,
            recommendation=rec,
        ))

    return sorted(scores, key=lambda s: s.score, reverse=True)


def _compute_city_profitability(snapshot: UnifiedSnapshot) -> list[CityProfitability]:
    """Cross-reference city revenue (from q-commerce/flipkart) with city RTO rates (from logistics)."""
    if not snapshot.logistics:
        return []

    # Build RTO rate lookup from logistics city breakdown.
    # canonical_city() resolves aliases (Bengaluru→Bangalore, Bombay→Mumbai, etc.)
    # so cross-platform city joins don't silently split into separate rows.
    rto_by_city: dict[str, float] = {}
    for c in snapshot.logistics.city_breakdown:
        key = canonical_city(c.city)
        if key:
            rto_by_city[key] = c.rto_rate

    # Collect city revenue from all platforms that report it
    city_revenue: dict[str, float] = {}

    if snapshot.shopify:
        for c in snapshot.shopify.city_breakdown:
            city = canonical_city(c.city)
            if city:
                city_revenue[city] = city_revenue.get(city, 0) + c.revenue

    if snapshot.flipkart:
        for c in snapshot.flipkart.order_summary.top_cities:
            city = canonical_city(str(c.get("city", "")))
            if city:
                city_revenue[city] = city_revenue.get(city, 0) + float(c.get("revenue", 0))

    if snapshot.zepto:
        for c in snapshot.zepto.city_breakdown:
            city = canonical_city(c.city)
            if city:
                city_revenue[city] = city_revenue.get(city, 0) + c.revenue

    if snapshot.blinkit:
        for c in snapshot.blinkit.city_breakdown:
            city = canonical_city(c.city)
            if city:
                city_revenue[city] = city_revenue.get(city, 0) + c.revenue

    # Compute profitability per city
    avg_ship = snapshot.logistics.avg_shipping_cost if snapshot.logistics else 70
    results = []
    for city, revenue in city_revenue.items():
        rto_rate = rto_by_city.get(city, 0)
        # Estimated RTO loss for this city
        # Approximate: (revenue / AOV) * rto_rate * avg_ship * 2
        estimated_orders = max(1, revenue / 500)  # rough AOV estimate
        city_rto_loss = estimated_orders * (rto_rate / 100) * avg_ship * 2
        net = round(revenue - city_rto_loss, 2)

        results.append(CityProfitability(
            city=city.title(),
            revenue=round(revenue, 2),
            rto_rate=rto_rate,
            rto_loss=round(city_rto_loss, 2),
            net_contribution=net,
        ))

    return sorted(results, key=lambda c: c.net_contribution, reverse=True)
