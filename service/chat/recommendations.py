"""
Smart alert engine — generates actionable recommendations from cross-channel data.
All functions are pure (no I/O). Takes UnifiedSnapshot + DerivedMetrics, returns alerts.
"""

from datetime import date, datetime
from service.chat.models import UnifiedSnapshot, DerivedMetrics, Alert


# ─── Festival Calendar (India) ───────────────────────────────────────────────
# Approximate dates — shift yearly, but close enough for alert triggers.
# Format: (month, day, name, category)

FESTIVALS_2026 = [
    (1, 26, "Republic Day Sales", "sale"),
    (2, 14, "Valentine's Day", "gifting"),
    (3, 8, "Women's Day", "gifting"),
    (3, 17, "Holi", "festival"),
    (3, 15, "IPL Season Starts", "sports"),
    (4, 14, "Baisakhi", "festival"),
    (5, 10, "Mother's Day", "gifting"),
    (5, 12, "Akshaya Tritiya", "festival"),
    (5, 31, "IPL Season Ends", "sports"),
    (6, 21, "Father's Day", "gifting"),
    (7, 17, "Eid ul-Adha", "festival"),
    (8, 8, "Raksha Bandhan", "gifting"),
    (8, 15, "Independence Day Sales", "sale"),
    (8, 16, "Janmashtami", "festival"),
    (9, 22, "Navratri Starts", "festival"),
    (10, 2, "Dussehra", "festival"),
    (10, 13, "Karwa Chauth", "gifting"),
    (10, 21, "Diwali", "festival"),
    (10, 23, "Bhai Dooj", "gifting"),
    (11, 11, "Singles Day Sales", "sale"),
    (11, 27, "Black Friday", "sale"),
    (12, 25, "Christmas", "gifting"),
    (12, 31, "New Year", "gifting"),
]

# ─── Seasonal product mapping ────────────────────────────────────────────────
SEASONAL_PUSH = {
    # month -> (product categories to push, reason)
    1: ("moisturizers, body lotions, lip balms", "Peak winter = dry skin demand"),
    2: ("gift sets, fragrances, skincare combos", "Valentine's Day gifting"),
    3: ("colour cosmetics, party wear", "Holi + spring occasion wear"),
    4: ("sunscreen, face wash, lightweight moisturizers", "Summer starting — UV demand peaks"),
    5: ("sunscreen, toners, gifting combos", "Peak summer + Mother's Day"),
    6: ("sunscreen, body sprays, deodorants", "Peak summer heat"),
    7: ("monsoon essentials, waterproof products", "Monsoon — fungal/waterproof demand"),
    8: ("rakhi gifts, skincare sets, premium products", "Raksha Bandhan + Independence Day"),
    9: ("festive wear, makeup, skincare kits", "Navratri buildup"),
    10: ("gift sets, premium combos, festive bundles", "Diwali + festive season peak"),
    11: ("deals & discounts, bulk combos", "Sale season — Black Friday + 11.11"),
    12: ("winter skincare, gift sets, new year combos", "Christmas + New Year gifting"),
}


def generate_alerts(snapshot: UnifiedSnapshot, metrics: DerivedMetrics) -> list[Alert]:
    """Generate all smart alerts from cross-channel data."""
    alerts: list[Alert] = []

    alerts.extend(_shopify_alerts(snapshot))
    alerts.extend(_campaign_fatigue_alerts(snapshot))
    alerts.extend(_budget_reallocation_alerts(snapshot))
    alerts.extend(_low_quality_keyword_alerts(snapshot))
    alerts.extend(_rto_alerts(snapshot, metrics))
    alerts.extend(_cod_rto_alerts(snapshot))
    alerts.extend(_pincode_rto_alerts(snapshot))
    alerts.extend(_underperforming_courier_alerts(metrics))
    alerts.extend(_oos_advertised_alerts(snapshot))
    alerts.extend(_margin_alerts(metrics))
    alerts.extend(_festival_alerts())
    alerts.extend(_seasonal_alerts())
    alerts.extend(_qcommerce_alerts(snapshot))

    # Sort: critical first, then warning, then info
    severity_order = {"critical": 0, "warning": 1, "info": 2}
    alerts.sort(key=lambda a: severity_order.get(a.severity, 3))

    return alerts


# ─── Shopify Alerts ──────────────────────────────────────────────────────────


def _shopify_alerts(snapshot: UnifiedSnapshot) -> list[Alert]:
    """Shopify-specific alerts: COD ratio, return rate, revenue decline, repeat rate."""
    alerts = []
    if not snapshot.shopify:
        return alerts

    o = snapshot.shopify.order_summary

    # High COD ratio
    cod_pct = 100 - o.prepaid_pct
    if cod_pct > 70 and o.total_orders > 50:
        alerts.append(Alert(
            severity="warning",
            category="margin",
            title=f"COD ratio too high: {cod_pct:.0f}% of orders",
            detail=f"{o.cod_orders} COD orders vs {o.prepaid_orders} prepaid. "
                   f"COD = higher RTO, slower cash flow, extra costs.",
            action="Add ₹50-100 prepaid discount. Show 'Faster Delivery' for prepaid. "
                   "Add UPI/GPay as payment option if missing. Target 50%+ prepaid.",
        ))

    # High return rate
    if o.return_rate > 15 and o.total_orders > 30:
        alerts.append(Alert(
            severity="warning",
            category="rto",
            title=f"Shopify return rate high: {o.return_rate:.1f}%",
            detail=f"{o.returned_orders} returns out of {o.total_orders} orders. "
                   f"Above 15% is a margin killer.",
            action="Check top-returned SKUs for sizing/quality issues. "
                   "Add better product photos and size guides. Consider QC audit.",
        ))

    # Revenue decline
    if o.revenue_growth_pct is not None and o.revenue_growth_pct < -15:
        alerts.append(Alert(
            severity="critical",
            category="margin",
            title=f"Revenue dropped {abs(o.revenue_growth_pct):.0f}% vs previous period",
            detail=f"₹{o.total_revenue:,.0f} this period vs ₹{o.previous_period_revenue:,.0f} last. "
                   f"Significant decline needs immediate attention.",
            action="Check: (1) Did ad spend drop? (2) Major stockout? (3) Website issues? "
                   "(4) Seasonal dip? Investigate top revenue SKUs first.",
        ))

    # Low repeat rate
    cs = snapshot.shopify.customer_summary
    if cs and cs.repeat_rate < 15 and cs.total_customers > 50:
        alerts.append(Alert(
            severity="info",
            category="margin",
            title=f"Low repeat customer rate: {cs.repeat_rate:.1f}%",
            detail=f"Only {cs.returning_customers} of {cs.total_customers} customers ordered again. "
                   f"You're over-relying on new customer acquisition.",
            action="Set up post-purchase WhatsApp/email flows. Launch a loyalty program. "
                   "Create subscription/auto-replenish for consumable SKUs.",
        ))

    # High-COD cities
    if snapshot.shopify.city_breakdown:
        high_cod_cities = [
            c for c in snapshot.shopify.city_breakdown
            if c.cod_pct > 80 and c.orders > 20
        ]
        if high_cod_cities:
            city_names = ", ".join(c.city for c in high_cod_cities[:3])
            alerts.append(Alert(
                severity="info",
                category="rto",
                title=f"{len(high_cod_cities)} cities with >80% COD",
                detail=f"High COD cities: {city_names}. These are RTO risk zones.",
                action="Consider partial prepaid or disable COD for these cities. "
                       "Cross-check with logistics RTO data for these pincodes.",
            ))

    return alerts


# ─── Campaign Alerts ─────────────────────────────────────────────────────────


def _campaign_fatigue_alerts(snapshot: UnifiedSnapshot) -> list[Alert]:
    """Flag campaigns with declining CTR + rising CPM (creative fatigue)."""
    alerts = []

    if snapshot.meta and snapshot.meta.campaigns:
        avg_ctr = snapshot.meta.ctr
        avg_cpm = snapshot.meta.cpm
        for c in snapshot.meta.campaigns:
            # Fatigue = CTR below 70% of account average AND CPM 1.5x above average
            if avg_ctr > 0 and c.ctr < avg_ctr * 0.7 and avg_cpm > 0 and c.cpm > avg_cpm * 1.5:
                alerts.append(Alert(
                    severity="warning",
                    category="campaign",
                    title=f"Creative fatigue: {c.campaign_name}",
                    detail=f"CTR {c.ctr:.2f}% (account avg {avg_ctr:.2f}%), CPM ₹{c.cpm:.0f} (avg ₹{avg_cpm:.0f}). Audience is seeing this too much.",
                    action="Refresh creative — try new hook in first 3 seconds, test UGC vs studio, or swap carousel order.",
                ))

    return alerts


def _budget_reallocation_alerts(snapshot: UnifiedSnapshot) -> list[Alert]:
    """Suggest shifting budget from low-ROAS to high-ROAS campaigns."""
    alerts = []

    all_campaigns = []
    if snapshot.meta:
        for c in snapshot.meta.campaigns:
            all_campaigns.append(("Meta", c.campaign_name, c.roas, c.spend))
    if snapshot.google:
        for c in snapshot.google.campaigns:
            all_campaigns.append(("Google", c.campaign_name, c.roas, c.spend))

    high_roas = [c for c in all_campaigns if c[2] >= 3.0]
    low_roas = [c for c in all_campaigns if c[2] < 1.5 and c[3] > 0]

    if high_roas and low_roas:
        top = high_roas[0]
        bottom = low_roas[0]
        alerts.append(Alert(
            severity="warning",
            category="campaign",
            title="Budget reallocation opportunity",
            detail=f'"{bottom[1]}" ({bottom[0]}) has ROAS {bottom[2]:.1f} with ₹{bottom[3]:,.0f} spend. '
                   f'"{top[1]}" ({top[0]}) has ROAS {top[2]:.1f} — it can absorb more budget.',
            action=f"Shift 30-50% of budget from {bottom[1]} to {top[1]}. Monitor for 3 days before scaling further.",
        ))

    return alerts


def _low_quality_keyword_alerts(snapshot: UnifiedSnapshot) -> list[Alert]:
    """Flag Google keywords with quality score < 5."""
    alerts = []
    # Note: keyword data is fetched separately via /keywords endpoint.
    # In the aggregator, we'd need to add keyword fetch. For now, this is a placeholder
    # that would be activated when keyword data is available in the snapshot.
    return alerts


# ─── RTO / Logistics Alerts ──────────────────────────────────────────────────


def _rto_alerts(snapshot: UnifiedSnapshot, metrics: DerivedMetrics) -> list[Alert]:
    """Flag overall high RTO rates."""
    alerts = []
    if not snapshot.logistics:
        return alerts

    rto_rate = snapshot.logistics.overall_rto_rate

    if rto_rate > 25:
        alerts.append(Alert(
            severity="critical",
            category="rto",
            title=f"RTO rate critically high: {rto_rate:.1f}%",
            detail=f"{snapshot.logistics.total_rto} out of {snapshot.logistics.total_shipments} shipments returned. "
                   f"Estimated loss: ₹{metrics.rto_loss:,.0f}.",
            action="Immediate: Enable address verification, disable COD for Tier 3 pincodes. "
                   "Add prepaid discount (₹50 off) to push prepaid adoption.",
        ))
    elif rto_rate > 15:
        alerts.append(Alert(
            severity="warning",
            category="rto",
            title=f"RTO rate above healthy range: {rto_rate:.1f}%",
            detail=f"{snapshot.logistics.total_rto} RTOs costing ₹{metrics.rto_loss:,.0f} in wasted shipping.",
            action="Introduce IVR/WhatsApp order confirmation for COD orders. "
                   "Consider partial prepaid (pay ₹99 now, rest on delivery).",
        ))

    return alerts


def _cod_rto_alerts(snapshot: UnifiedSnapshot) -> list[Alert]:
    """Flag if COD RTO is significantly worse than prepaid."""
    alerts = []
    if not snapshot.logistics:
        return alerts

    cod_rto = snapshot.logistics.cod_rto_rate
    prepaid_rto = snapshot.logistics.prepaid_rto_rate

    if cod_rto > 25:
        alerts.append(Alert(
            severity="critical",
            category="rto",
            title=f"COD RTO rate: {cod_rto:.1f}% — profitability killer",
            detail=f"COD RTO {cod_rto:.1f}% vs prepaid RTO {prepaid_rto:.1f}%. "
                   f"COD is {cod_rto/max(prepaid_rto, 0.1):.1f}x worse.",
            action="Push prepaid hard: ₹50-100 discount on prepaid, show 'Faster Delivery' badge. "
                   "Disable COD for orders above ₹2000 or for pincodes with >30% RTO.",
        ))

    return alerts


def _pincode_rto_alerts(snapshot: UnifiedSnapshot) -> list[Alert]:
    """Flag pincodes with very high RTO rates."""
    alerts = []
    if not snapshot.logistics:
        return alerts

    bad_pincodes = [
        p for p in snapshot.logistics.top_rto_pincodes
        if p.rto_rate > 40 and p.shipments >= 10
    ]

    if bad_pincodes:
        top3 = bad_pincodes[:3]
        pincode_str = ", ".join(
            f"{p.pincode} ({p.city}, {p.rto_rate:.0f}% RTO)"
            for p in top3
        )
        alerts.append(Alert(
            severity="warning",
            category="rto",
            title=f"{len(bad_pincodes)} pincodes with >40% RTO rate",
            detail=f"Worst: {pincode_str}. These pincodes are burning shipping budget.",
            action="Disable COD for these pincodes immediately. Add to blacklist or require prepaid-only.",
        ))

    return alerts


def _underperforming_courier_alerts(metrics: DerivedMetrics) -> list[Alert]:
    """Flag logistics providers with poor efficiency scores."""
    alerts = []
    for p in metrics.provider_efficiency:
        if p.recommendation == "switch":
            alerts.append(Alert(
                severity="warning",
                category="rto",
                title=f"Underperforming courier: {p.provider}",
                detail=f"Score {p.score}/100 — delivery rate {p.delivery_rate:.1f}%, "
                       f"RTO {p.rto_rate:.1f}%, avg {p.avg_delivery_days:.1f} days, ₹{p.avg_cost:.0f}/shipment.",
                action=f"Reduce allocation to {p.provider}. Test shifting volume to your top-scoring provider.",
            ))
    return alerts


# ─── Inventory Alerts ────────────────────────────────────────────────────────


def _oos_advertised_alerts(snapshot: UnifiedSnapshot) -> list[Alert]:
    """Flag out-of-stock products that have active ad campaigns."""
    alerts = []

    # Amazon: OOS products with active ads
    if snapshot.amazon:
        oos_asins = {
            p.asin for p in snapshot.amazon.top_products
            if p.quantity_available == 0
        }
        active_campaigns = [
            c for c in snapshot.amazon.ad_campaigns
            if c.state == "ENABLED" and c.spend > 0
        ]
        if oos_asins and active_campaigns:
            alerts.append(Alert(
                severity="critical",
                category="inventory",
                title=f"Amazon: {len(oos_asins)} OOS products may have active ads",
                detail="You have out-of-stock ASINs while running Sponsored Products. "
                       "This wastes ad spend and tanks your listing rank.",
                action="Pause SP campaigns for OOS ASINs immediately. Restock and relaunch.",
            ))

    # Flipkart: OOS listings
    if snapshot.flipkart and snapshot.flipkart.out_of_stock_listings > 0:
        oos = snapshot.flipkart.out_of_stock_listings
        total = snapshot.flipkart.active_listings
        if snapshot.flipkart.ad_campaigns:
            alerts.append(Alert(
                severity="warning",
                category="inventory",
                title=f"Flipkart: {oos}/{total} listings out of stock with active ads",
                detail="Running PLA/PCA ads while products are OOS = wasted budget + poor seller score.",
                action="Pause ads for OOS SKUs. Prioritize restocking top-revenue SKUs.",
            ))

    # Blinkit: Low inventory days
    if snapshot.blinkit:
        low_inv = [
            p for p in snapshot.blinkit.products
            if p.inventory_days is not None and p.inventory_days <= 2 and p.revenue > 0
        ]
        if low_inv:
            names = ", ".join(p.product_name for p in low_inv[:3])
            alerts.append(Alert(
                severity="warning",
                category="inventory",
                title=f"Blinkit: {len(low_inv)} products with ≤2 days inventory",
                detail=f"Low stock: {names}. Stockout on Blinkit = lost dark store placement.",
                action="Rush restock to Blinkit warehouse. Increase safety stock for top movers.",
            ))

    return alerts


# ─── Margin Alerts ───────────────────────────────────────────────────────────


def _margin_alerts(metrics: DerivedMetrics) -> list[Alert]:
    """Flag margin erosion from ROAS/TACoS/RTO combination."""
    alerts = []

    if metrics.true_roas is not None and metrics.true_roas < 2.0 and metrics.total_ad_spend > 0:
        alerts.append(Alert(
            severity="critical",
            category="margin",
            title=f"True ROAS below 2.0: {metrics.true_roas}",
            detail=f"After accounting for ₹{metrics.rto_loss:,.0f} in RTO losses, your effective ROAS is {metrics.true_roas}. "
                   f"You're likely losing money on every ad rupee.",
            action="Cut underperforming campaigns immediately. Focus spend on ROAS >3 campaigns only. "
                   "Fix RTO before scaling ad spend.",
        ))

    if metrics.blended_tacos is not None and metrics.blended_tacos > 15:
        alerts.append(Alert(
            severity="warning",
            category="margin",
            title=f"TACoS too high: {metrics.blended_tacos:.1f}%",
            detail=f"Total ad spend ₹{metrics.total_ad_spend:,.0f} is {metrics.blended_tacos:.1f}% of ₹{metrics.total_revenue:,.0f} revenue. "
                   f"Healthy TACoS is 8-12%.",
            action="Reduce ad dependency: invest in SEO, email marketing, WhatsApp retention. "
                   "Optimize campaigns to improve efficiency before adding more budget.",
        ))

    if metrics.cod_profitability_impact and metrics.cod_profitability_impact > 50000:
        alerts.append(Alert(
            severity="warning",
            category="margin",
            title=f"COD costing ₹{metrics.cod_profitability_impact:,.0f} extra vs prepaid",
            detail="The difference in RTO rates between COD and prepaid orders is eating into margins.",
            action="Target 50%+ prepaid ratio. Offer: free shipping on prepaid, ₹50 discount, "
                   "or 'Express Delivery' badge for prepaid orders.",
        ))

    return alerts


# ─── Festival / Seasonal Alerts ──────────────────────────────────────────────


def _festival_alerts() -> list[Alert]:
    """Alert about upcoming festivals within 21 days."""
    alerts = []
    today = date.today()

    for month, day, name, category in FESTIVALS_2026:
        try:
            fest_date = date(today.year, month, day)
        except ValueError:
            continue

        days_until = (fest_date - today).days

        if 0 < days_until <= 21:
            if days_until <= 7:
                severity = "critical"
                urgency = "THIS WEEK"
            else:
                severity = "info"
                urgency = f"in {days_until} days"

            if category == "festival":
                action = (f"Launch festival-specific creatives NOW. Increase daily budget by 30-50%. "
                          f"Stock up inventory — demand spikes 3-5 days before {name}.")
            elif category == "gifting":
                action = (f"Push gift sets and combo bundles. Add gift wrapping option. "
                          f"Target gifting keywords in Google/Amazon ads.")
            elif category == "sale":
                action = (f"Prepare sale-specific landing pages and bundles. "
                          f"Pre-warm audiences with teaser ads 5-7 days before.")
            else:
                action = f"Align campaigns with {name} themes. Test seasonal creatives."

            alerts.append(Alert(
                severity=severity,
                category="festival",
                title=f"{name} — {urgency}",
                detail=f"{name} is on {fest_date.strftime('%b %d')}. "
                       f"Indian D2C brands typically see 2-4x order volume during this period.",
                action=action,
            ))

    return alerts


def _seasonal_alerts() -> list[Alert]:
    """Alert about seasonal product opportunities."""
    alerts = []
    current_month = date.today().month

    if current_month in SEASONAL_PUSH:
        products, reason = SEASONAL_PUSH[current_month]
        alerts.append(Alert(
            severity="info",
            category="festival",
            title=f"Seasonal push: {products}",
            detail=reason,
            action=f"Increase ad budget for {products}. Update Meta/Google creatives with seasonal messaging. "
                   f"Ensure inventory is stocked for these SKUs across all channels.",
        ))

    return alerts


# ─── Q-Commerce Alerts ───────────────────────────────────────────────────────


def _qcommerce_alerts(snapshot: UnifiedSnapshot) -> list[Alert]:
    """Alerts specific to quick-commerce platforms (Blinkit, Zepto)."""
    alerts = []

    if snapshot.blinkit:
        # Low fill rate
        if snapshot.blinkit.fill_rate is not None and snapshot.blinkit.fill_rate < 80:
            alerts.append(Alert(
                severity="warning",
                category="qcommerce",
                title=f"Blinkit fill rate low: {snapshot.blinkit.fill_rate:.0f}%",
                detail="Orders are being placed but not fulfilled. This hurts your dark store ranking "
                       "and customer experience.",
                action="Increase stock at low-performing dark stores. Check which cities have lowest fill rates.",
            ))

        # High return rate for q-commerce
        if snapshot.blinkit.return_rate > 10:
            alerts.append(Alert(
                severity="warning",
                category="qcommerce",
                title=f"Blinkit return rate high: {snapshot.blinkit.return_rate:.1f}%",
                detail="Q-commerce return rate above 10% is unusual. May indicate product quality or "
                       "packaging issues in transit.",
                action="Check top returned products. Review packaging for dark store handling.",
            ))

    if snapshot.zepto:
        if snapshot.zepto.return_rate > 10:
            alerts.append(Alert(
                severity="warning",
                category="qcommerce",
                title=f"Zepto return rate high: {snapshot.zepto.return_rate:.1f}%",
                detail="Returns above 10% on Zepto eat into already-thin q-commerce margins.",
                action="Investigate top returned SKUs. Consider removing problematic products from Zepto catalog.",
            ))

    return alerts
