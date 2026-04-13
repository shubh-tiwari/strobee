"""
Smart alert engine — generates actionable recommendations from cross-channel data.
All functions are pure (no I/O). Takes UnifiedSnapshot + DerivedMetrics + optional
Brand, returns alerts.

When brand is provided (and has category / primary_market_tier set), alert
thresholds are pulled from service/chat/benchmarks.py — category-aware for
margin/CAC/repeat-rate, tier-aware for COD/RTO. When brand is None or fields
are unset, we fall back to generic "other" / "mixed" defaults (≈ the pre-3C
hardcoded values).
"""

from datetime import date, datetime
from typing import Optional

from service.chat.benchmarks import (
    get_category_benchmarks,
    get_tier_benchmarks,
)
from service.chat.models import UnifiedSnapshot, DerivedMetrics, Alert
from service.db.models import Brand


# ─── Festival Calendar (India) ───────────────────────────────────────────────
# Approximate dates — shift yearly, but close enough for alert triggers.
# Each entry: (month, day, name, type, applicable_categories)
#   type: festival | gifting | sports | sale
#   applicable_categories: None = universal (all brands); otherwise a set of
#     brand categories this festival actually drives purchase intent for.
#     A fitness supplements brand doesn't need Raksha Bandhan gifting alerts,
#     and a B2C electronics brand has no stake in Karwa Chauth. Filtering
#     prevents noise that undermines the "sharp operator" tone.

_ALL_GIFTABLE = {"skincare", "fashion", "wellness", "home"}
# Universal sale events — every D2C brand runs something around these

FESTIVALS_2026 = [
    (1, 26, "Republic Day Sales",      "sale",     None),                       # universal
    (2, 14, "Valentine's Day",         "gifting",  _ALL_GIFTABLE | {"supplements"}),
    (3, 8,  "Women's Day",             "gifting",  _ALL_GIFTABLE),
    (3, 17, "Holi",                    "festival", {"skincare", "fmcg", "fashion", "home"}),
    (3, 15, "IPL Season Starts",       "sports",   {"supplements", "fashion", "electronics", "fmcg"}),
    (4, 14, "Baisakhi",                "festival", {"fashion", "home", "fmcg"}),
    (5, 10, "Mother's Day",            "gifting",  _ALL_GIFTABLE | {"supplements"}),
    (5, 12, "Akshaya Tritiya",         "festival", {"fashion", "home"}),          # jewelry/fashion peak
    (5, 31, "IPL Season Ends",         "sports",   {"supplements", "fashion", "electronics", "fmcg"}),
    (6, 21, "Father's Day",            "gifting",  {"electronics", "fashion", "wellness", "supplements"}),
    (7, 17, "Eid ul-Adha",             "festival", {"fashion", "home", "fmcg"}),
    (8, 8,  "Raksha Bandhan",          "gifting",  _ALL_GIFTABLE),
    (8, 15, "Independence Day Sales",  "sale",     None),                       # universal
    (8, 16, "Janmashtami",             "festival", {"home", "fmcg"}),
    (9, 22, "Navratri Starts",         "festival", {"fashion", "skincare", "home", "fmcg"}),
    (10, 2, "Dussehra",                "festival", None),                       # universal peak
    (10, 13, "Karwa Chauth",           "gifting",  _ALL_GIFTABLE),
    (10, 21, "Diwali",                 "festival", None),                       # universal mega-event
    (10, 23, "Bhai Dooj",              "gifting",  _ALL_GIFTABLE),
    (11, 11, "Singles Day Sales",      "sale",     None),                       # universal
    (11, 27, "Black Friday",           "sale",     None),                       # universal
    (12, 25, "Christmas",              "gifting",  _ALL_GIFTABLE | {"fmcg"}),
    (12, 31, "New Year",               "gifting",  None),                       # universal
]

# ─── Seasonal product mapping ────────────────────────────────────────────────
# month -> (products, reason, applicable_categories).
# applicable_categories: None = universal; otherwise only fires for matched
# brand categories. Without this, a supplements brand got "push moisturizers"
# advice in January — exactly the generic marketing noise we want to kill.

SEASONAL_PUSH: dict[int, tuple[str, str, set[str] | None]] = {
    1: (
        "moisturizers, body lotions, lip balms",
        "Peak winter = dry skin demand",
        {"skincare", "wellness"},
    ),
    2: (
        "gift sets, fragrances, skincare combos",
        "Valentine's Day gifting",
        {"skincare", "fashion", "wellness", "home"},
    ),
    3: (
        "colour cosmetics, party wear",
        "Holi + spring occasion wear",
        {"skincare", "fashion"},
    ),
    4: (
        "sunscreen, face wash, lightweight moisturizers",
        "Summer starting — UV demand peaks",
        {"skincare", "wellness"},
    ),
    5: (
        "sunscreen, toners, gifting combos",
        "Peak summer + Mother's Day",
        {"skincare", "wellness", "fashion", "home"},
    ),
    6: (
        "sunscreen, body sprays, deodorants",
        "Peak summer heat",
        {"skincare", "wellness"},
    ),
    7: (
        "monsoon essentials, waterproof products",
        "Monsoon — fungal/waterproof demand",
        {"skincare", "fashion", "wellness", "home"},
    ),
    8: (
        "rakhi gifts, skincare sets, premium products",
        "Raksha Bandhan + Independence Day",
        {"skincare", "fashion", "wellness", "home"},
    ),
    9: (
        "festive wear, makeup, skincare kits",
        "Navratri buildup",
        {"skincare", "fashion", "home"},
    ),
    10: (
        "gift sets, premium combos, festive bundles",
        "Diwali + festive season peak",
        None,  # universal — every D2C brand ramps for Diwali
    ),
    11: (
        "deals & discounts, bulk combos",
        "Sale season — Black Friday + 11.11",
        None,  # universal
    ),
    12: (
        "winter skincare, gift sets, new year combos",
        "Christmas + New Year gifting",
        {"skincare", "fashion", "wellness", "home", "fmcg"},
    ),
}


def _festival_applies(festival_cats: Optional[set[str]], brand_cat: Optional[str]) -> bool:
    """
    A festival applies to a brand when:
      - festival_cats is None (universal event — everyone ramps for Diwali/BF),
      - OR the brand's category is in the festival's set.
    When the brand has no declared category, we show only universal events —
    silent on category-specific ones to avoid generic-gifting noise.
    """
    if festival_cats is None:
        return True
    if not brand_cat:
        return False
    return brand_cat in festival_cats


def generate_alerts(
    snapshot: UnifiedSnapshot,
    metrics: DerivedMetrics,
    brand: Optional[Brand] = None,
    prev_snapshot: Optional[UnifiedSnapshot] = None,
) -> list[Alert]:
    """
    Generate all smart alerts from cross-channel data.

    When `brand` is provided, category- and tier-specific thresholds are used.
    Otherwise falls back to generic defaults (see benchmarks.py).

    When `prev_snapshot` (typically ~7 days old) is provided, trend-based alerts
    such as creative fatigue fire based on WoW deltas rather than instantaneous
    values. Without it, trend alerts stay silent — new brands without history
    won't get false-positive fatigue warnings.
    """
    cat_bm = get_category_benchmarks(brand.category if brand else None)
    tier_bm = get_tier_benchmarks(brand.primary_market_tier if brand else None)

    alerts: list[Alert] = []

    alerts.extend(_shopify_alerts(snapshot, cat_bm, tier_bm))
    alerts.extend(_campaign_fatigue_alerts(snapshot, prev_snapshot))
    alerts.extend(_budget_reallocation_alerts(snapshot))
    alerts.extend(_rto_alerts(snapshot, metrics, tier_bm))
    alerts.extend(_cod_rto_alerts(snapshot, tier_bm))
    alerts.extend(_pincode_rto_alerts(snapshot))
    alerts.extend(_underperforming_courier_alerts(metrics))
    alerts.extend(_oos_advertised_alerts(snapshot))
    alerts.extend(_margin_alerts(metrics, cat_bm))
    alerts.extend(_festival_alerts(brand))
    alerts.extend(_seasonal_alerts(brand))
    alerts.extend(_qcommerce_alerts(snapshot))

    # Sort: critical first, then warning, then info
    severity_order = {"critical": 0, "warning": 1, "info": 2}
    alerts.sort(key=lambda a: severity_order.get(a.severity, 3))

    return alerts


# ─── Shopify Alerts ──────────────────────────────────────────────────────────


def _shopify_alerts(
    snapshot: UnifiedSnapshot,
    cat_bm: dict,
    tier_bm: dict,
) -> list[Alert]:
    """Shopify-specific alerts: COD ratio, return rate, revenue decline, repeat rate."""
    alerts = []
    if not snapshot.shopify:
        return alerts

    o = snapshot.shopify.order_summary

    # High COD ratio — threshold depends on market tier
    # (Tier-3 markets legitimately sit at 75-85% COD; flagging there is noise.)
    cod_pct = 100 - o.prepaid_pct
    cod_threshold = tier_bm["cod_pct_warning"]
    if cod_pct > cod_threshold and o.total_orders > 50:
        alerts.append(Alert(
            severity="warning",
            category="margin",
            title=f"COD ratio above tier baseline: {cod_pct:.0f}% of orders",
            detail=f"{o.cod_orders} COD orders vs {o.prepaid_orders} prepaid "
                   f"(warning threshold for this market tier: {cod_threshold}%). "
                   f"COD = higher RTO, slower cash flow, extra costs.",
            action="Add ₹50-100 prepaid discount. Show 'Faster Delivery' for prepaid. "
                   "Add UPI/GPay as payment option if missing. Push prepaid mix up.",
        ))

    # High return rate — threshold depends on category (fashion ~25% baseline, FMCG ~8%)
    return_threshold = cat_bm["return_rate_warning"]
    if o.return_rate > return_threshold and o.total_orders > 30:
        alerts.append(Alert(
            severity="warning",
            category="rto",
            title=f"Shopify return rate above category baseline: {o.return_rate:.1f}%",
            detail=f"{o.returned_orders} returns out of {o.total_orders} orders. "
                   f"Category baseline flags anything above {return_threshold}%.",
            action="Check top-returned SKUs for sizing/quality issues. "
                   "Add better product photos and size guides. Consider QC audit.",
        ))

    # Revenue decline — universal (not category-dependent)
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

    # Low repeat rate — category-dependent
    # (electronics legitimately sit at <10% repeat; supplements expect >30%)
    cs = snapshot.shopify.customer_summary
    repeat_floor = cat_bm["repeat_rate_floor"]
    if cs and cs.repeat_rate < repeat_floor and cs.total_customers > 50:
        alerts.append(Alert(
            severity="info",
            category="margin",
            title=f"Repeat rate below category baseline: {cs.repeat_rate:.1f}%",
            detail=f"Only {cs.returning_customers} of {cs.total_customers} customers ordered again. "
                   f"Category baseline is {repeat_floor}%+ — you're over-relying on new acquisition.",
            action="Set up post-purchase WhatsApp/email flows. Launch a loyalty program. "
                   "Create subscription/auto-replenish for consumable SKUs.",
        ))

    # High-COD cities — threshold tier-aware
    high_cod_pct = tier_bm["high_cod_city_pct"]
    if snapshot.shopify.city_breakdown:
        high_cod_cities = [
            c for c in snapshot.shopify.city_breakdown
            if c.cod_pct > high_cod_pct and c.orders > 20
        ]
        if high_cod_cities:
            city_names = ", ".join(c.city for c in high_cod_cities[:3])
            alerts.append(Alert(
                severity="info",
                category="rto",
                title=f"{len(high_cod_cities)} cities with >{high_cod_pct:.0f}% COD",
                detail=f"High COD cities: {city_names}. These are RTO risk zones.",
                action="Consider partial prepaid or disable COD for these cities. "
                       "Cross-check with logistics RTO data for these pincodes.",
            ))

    return alerts


# ─── Campaign Alerts ─────────────────────────────────────────────────────────


def _campaign_fatigue_alerts(
    snapshot: UnifiedSnapshot,
    prev_snapshot: Optional[UnifiedSnapshot] = None,
) -> list[Alert]:
    """
    Flag true creative fatigue: CTR declined >20% WoW AND CPM rose >20% WoW
    on the same campaign.

    Fatigue is a TREND — "CTR went down, CPM went up over 7 days" — not
    "this campaign is worse than account average." The old point-in-time
    definition fired on underperforming new campaigns, bad targeting, etc.,
    which led to the wrong fix (refresh creative) vs the right one (kill/re-target).

    Requires `prev_snapshot` (~7d old). When absent → silent; no false positives
    for brands without WoW history yet.
    """
    alerts = []

    if not prev_snapshot or not prev_snapshot.meta or not snapshot.meta:
        return alerts

    prev_by_name = {c.campaign_name: c for c in prev_snapshot.meta.campaigns}

    for c in snapshot.meta.campaigns:
        prev = prev_by_name.get(c.campaign_name)
        if not prev or prev.ctr <= 0 or prev.cpm <= 0:
            continue

        ctr_drop_pct = (prev.ctr - c.ctr) / prev.ctr * 100
        cpm_rise_pct = (c.cpm - prev.cpm) / prev.cpm * 100

        if ctr_drop_pct > 20 and cpm_rise_pct > 20:
            alerts.append(Alert(
                severity="warning",
                category="campaign",
                title=f"Creative fatigue: {c.campaign_name}",
                detail=(
                    f"CTR dropped {ctr_drop_pct:.0f}% WoW "
                    f"({prev.ctr:.2f}% → {c.ctr:.2f}%) and "
                    f"CPM rose {cpm_rise_pct:.0f}% "
                    f"(₹{prev.cpm:.0f} → ₹{c.cpm:.0f}). "
                    f"Classic signs your audience has seen this creative too often."
                ),
                action="Refresh creative — try new hook in first 3 seconds, test UGC vs studio, or swap carousel order.",
            ))

    return alerts


def _budget_reallocation_alerts(snapshot: UnifiedSnapshot) -> list[Alert]:
    """
    Suggest shifting budget from low-ROAS to high-ROAS campaigns — but ONLY when
    the high-ROAS campaign has room to absorb more spend.

    Scale-ceiling guard: retargeting campaigns are structurally high-ROAS (small
    warm-audience base) and saturate fast. Telling a founder to pump budget into
    a campaign already consuming >40% of account spend usually destroys that
    ROAS within a week. Apples-to-oranges comparisons (prospecting vs retargeting)
    are the most common misdirection the old version caused.
    """
    alerts = []

    all_campaigns = []  # (platform, name, roas, spend)
    if snapshot.meta:
        for c in snapshot.meta.campaigns:
            all_campaigns.append(("Meta", c.campaign_name, c.roas, c.spend))
    if snapshot.google:
        for c in snapshot.google.campaigns:
            all_campaigns.append(("Google", c.campaign_name, c.roas, c.spend))

    if not all_campaigns:
        return alerts

    total_spend = sum(c[3] for c in all_campaigns)
    if total_spend <= 0:
        return alerts

    # Best absorption candidate = high ROAS AND currently <40% of total spend.
    SCALE_CEILING_PCT = 40
    scalable_high_roas = sorted(
        [c for c in all_campaigns if c[2] >= 3.0 and c[3] / total_spend * 100 < SCALE_CEILING_PCT],
        key=lambda c: c[2],
        reverse=True,
    )
    # Worst performer = ROAS < 1.5 with meaningful spend.
    low_roas = sorted(
        [c for c in all_campaigns if c[2] < 1.5 and c[3] > 0],
        key=lambda c: c[2],
    )

    if scalable_high_roas and low_roas:
        top = scalable_high_roas[0]
        bottom = low_roas[0]
        top_share_pct = top[3] / total_spend * 100
        alerts.append(Alert(
            severity="warning",
            category="campaign",
            title="Budget reallocation opportunity",
            detail=(
                f'"{bottom[1]}" ({bottom[0]}) has ROAS {bottom[2]:.1f} with ₹{bottom[3]:,.0f} spend. '
                f'"{top[1]}" ({top[0]}) has ROAS {top[2]:.1f} at only {top_share_pct:.0f}% of '
                f'account spend — it has room to absorb more.'
            ),
            action=f"Shift 30-50% of budget from {bottom[1]} to {top[1]}. Monitor for 3 days "
                   "before scaling further. Watch for ROAS decay as you push more — high-ROAS "
                   "campaigns saturate, especially retargeting.",
        ))
    elif low_roas and not scalable_high_roas:
        # We have losers but no headroom in winners — different problem, different fix.
        bottom = low_roas[0]
        alerts.append(Alert(
            severity="warning",
            category="campaign",
            title="Low-ROAS campaign with no clear scale target",
            detail=(
                f'"{bottom[1]}" ({bottom[0]}) has ROAS {bottom[2]:.1f} with ₹{bottom[3]:,.0f} spend. '
                f"No high-ROAS campaign is currently sitting below {SCALE_CEILING_PCT}% of account "
                f"spend, so there's no obvious place to shift this budget TO."
            ),
            action=f"Pause {bottom[1]} and reclaim budget, don't reallocate. Open a new prospecting "
                   "campaign with a different angle, or let total spend drop until you find a winner.",
        ))

    return alerts


# ─── RTO / Logistics Alerts ──────────────────────────────────────────────────


def _rto_alerts(
    snapshot: UnifiedSnapshot,
    metrics: DerivedMetrics,
    tier_bm: dict,
) -> list[Alert]:
    """Flag overall high RTO rates (tier-aware — Tier-3 tolerates higher baseline)."""
    alerts = []
    if not snapshot.logistics:
        return alerts

    # Min-sample gate: account-level rate is noise below 50 shipments.
    if snapshot.logistics.total_shipments < 50:
        return alerts

    rto_rate = snapshot.logistics.overall_rto_rate
    critical_threshold = tier_bm["rto_rate_critical"]
    warning_threshold = tier_bm["rto_rate_warning"]

    if rto_rate > critical_threshold:
        alerts.append(Alert(
            severity="critical",
            category="rto",
            title=f"RTO rate critically high for this market tier: {rto_rate:.1f}%",
            detail=f"{snapshot.logistics.total_rto} out of {snapshot.logistics.total_shipments} shipments returned "
                   f"(critical threshold for this tier: {critical_threshold}%). "
                   f"Estimated loss: ₹{metrics.rto_loss:,.0f}.",
            action="Immediate: Enable address verification, disable COD for Tier 3 pincodes. "
                   "Add prepaid discount (₹50 off) to push prepaid adoption.",
        ))
    elif rto_rate > warning_threshold:
        alerts.append(Alert(
            severity="warning",
            category="rto",
            title=f"RTO rate above healthy range for this market tier: {rto_rate:.1f}%",
            detail=f"{snapshot.logistics.total_rto} RTOs costing ₹{metrics.rto_loss:,.0f} in wasted shipping "
                   f"(warning threshold for this tier: {warning_threshold}%).",
            action="Introduce IVR/WhatsApp order confirmation for COD orders. "
                   "Consider partial prepaid (pay ₹99 now, rest on delivery).",
        ))

    return alerts


def _cod_rto_alerts(snapshot: UnifiedSnapshot, tier_bm: dict) -> list[Alert]:
    """Flag if COD RTO is significantly worse than prepaid (tier-aware threshold)."""
    alerts = []
    if not snapshot.logistics:
        return alerts

    # Min-sample gate: COD rate is noise below 30 COD shipments.
    total_cod_shipments = sum(
        p.cod_shipments for p in snapshot.logistics.provider_breakdown
    )
    if total_cod_shipments < 30:
        return alerts

    cod_rto = snapshot.logistics.cod_rto_rate
    prepaid_rto = snapshot.logistics.prepaid_rto_rate
    threshold = tier_bm["cod_rto_rate_critical"]

    if cod_rto > threshold:
        alerts.append(Alert(
            severity="critical",
            category="rto",
            title=f"COD RTO above tier threshold: {cod_rto:.1f}% — profitability killer",
            detail=f"COD RTO {cod_rto:.1f}% vs prepaid RTO {prepaid_rto:.1f}% "
                   f"(critical threshold for this tier: {threshold}%). "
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

    # Amazon ASIN↔campaign mapping is not currently available in our aggregator
    # — the old "X OOS products MAY have active ads" phrasing was never precise
    # enough to act on. Dropped here; re-enable when the Amazon client exposes
    # which ASINs each SP campaign targets. Tracked as a follow-up.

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


def _margin_alerts(metrics: DerivedMetrics, cat_bm: dict) -> list[Alert]:
    """Flag margin erosion from ROAS/TACoS/RTO combination (category-aware)."""
    alerts = []

    # When contribution_roas is available (brand set gross_margin_pct), it's the
    # honest metric — use it as the primary alert and SKIP the roas_after_rto
    # alert to avoid double-firing on the same underlying issue.
    # When it's not available, fall back to roas_after_rto vs category floor.
    if metrics.contribution_roas is not None and metrics.total_ad_spend > 0:
        cr = metrics.contribution_roas
        margin = metrics.gross_margin_used_pct
        if cr < 1.0:
            alerts.append(Alert(
                severity="critical",
                category="margin",
                title=f"Contribution ROAS below break-even: {cr}",
                detail=f"At {margin}% gross margin, every ₹1 of ad spend is generating "
                       f"₹{cr:.2f} of gross profit. You're losing money on each ad rupee "
                       f"(break-even needs contribution ROAS ≥ 1.0; healthy is ≥ 1.5).",
                action="Pause campaigns with ROAS (after RTO) below "
                       f"{1.0 / (margin/100):.1f}. At your margin, anything below that "
                       "is definitionally loss-making. Fix product margin or courier "
                       "cost before scaling further.",
            ))
        elif cr < 1.5:
            alerts.append(Alert(
                severity="warning",
                category="margin",
                title=f"Contribution ROAS thin: {cr}",
                detail=f"At {margin}% margin, you're making ₹{cr:.2f} of gross profit per "
                       f"₹1 of ad spend — above break-even but well below healthy (≥ 1.5). "
                       f"Leaves no room for payment fees, coupons, or post-delivery returns.",
                action="Shift budget from ROAS (after RTO) <2.0 campaigns to top-ROAS ones. "
                       "Consider a prepaid discount to cut RTO losses.",
            ))
    else:
        # Fallback path — no margin data, use the ROAS-after-RTO category floor
        roas_floor = cat_bm["roas_after_rto_floor"]
        if (
            metrics.roas_after_rto is not None
            and metrics.roas_after_rto < roas_floor
            and metrics.total_ad_spend > 0
        ):
            alerts.append(Alert(
                severity="critical",
                category="margin",
                title=f"ROAS after RTO below category floor ({roas_floor}): {metrics.roas_after_rto}",
                detail=f"After accounting for ₹{metrics.rto_loss:,.0f} in RTO shipping losses, "
                       f"ROAS is {metrics.roas_after_rto} (category floor: {roas_floor}). "
                       f"This is BEFORE COGS, payment fees, and coupons — real contribution "
                       f"ROAS is materially lower. You're very likely losing money on each ad rupee. "
                       f"Set gross_margin_pct in Brand Profile to see the honest contribution ROAS.",
                action=f"Cut underperforming campaigns immediately. Focus spend on campaigns "
                       f"above {roas_floor * 1.5:.1f} ROAS only. Fix RTO before scaling ad spend.",
            ))

    tacos_max = cat_bm["tacos_max"]
    if metrics.blended_tacos is not None and metrics.blended_tacos > tacos_max:
        alerts.append(Alert(
            severity="warning",
            category="margin",
            title=f"TACoS above category ceiling ({tacos_max}%): {metrics.blended_tacos:.1f}%",
            detail=f"Total ad spend ₹{metrics.total_ad_spend:,.0f} is {metrics.blended_tacos:.1f}% of "
                   f"₹{metrics.total_revenue:,.0f} revenue. Category ceiling is {tacos_max}%.",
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


def _festival_alerts(brand: Optional[Brand] = None) -> list[Alert]:
    """
    Alert about upcoming festivals within 21 days, filtered by brand category.
    A fitness supplements brand won't get Raksha Bandhan gifting noise; a skincare
    brand won't see IPL season alerts.
    """
    alerts = []
    today = date.today()
    brand_cat = brand.category if brand else None

    for month, day, name, ftype, festival_cats in FESTIVALS_2026:
        if not _festival_applies(festival_cats, brand_cat):
            continue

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

            if ftype == "festival":
                action = (f"Launch festival-specific creatives NOW. Increase daily budget by 30-50%. "
                          f"Stock up inventory — demand spikes 3-5 days before {name}.")
            elif ftype == "gifting":
                action = (f"Push gift sets and combo bundles. Add gift wrapping option. "
                          f"Target gifting keywords in Google/Amazon ads.")
            elif ftype == "sale":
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


def _seasonal_alerts(brand: Optional[Brand] = None) -> list[Alert]:
    """Alert about seasonal product opportunities — filtered by brand category."""
    alerts = []
    current_month = date.today().month
    brand_cat = brand.category if brand else None

    if current_month in SEASONAL_PUSH:
        products, reason, applicable_cats = SEASONAL_PUSH[current_month]
        if not _festival_applies(applicable_cats, brand_cat):
            return alerts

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

        # High return rate for q-commerce.
        # Baseline for Blinkit/Zepto is typically 1–3%; >5% is a real signal.
        if snapshot.blinkit.return_rate > 5:
            alerts.append(Alert(
                severity="warning",
                category="qcommerce",
                title=f"Blinkit return rate elevated: {snapshot.blinkit.return_rate:.1f}%",
                detail="Q-commerce baseline is 1–3%. Above 5% usually indicates product quality or "
                       "packaging issues in transit.",
                action="Check top returned products. Review packaging for dark store handling.",
            ))

    if snapshot.zepto:
        if snapshot.zepto.return_rate > 5:
            alerts.append(Alert(
                severity="warning",
                category="qcommerce",
                title=f"Zepto return rate elevated: {snapshot.zepto.return_rate:.1f}%",
                detail=f"Q-commerce baseline is 1–3%. Zepto's {snapshot.zepto.return_rate:.1f}% "
                       "is eating into already-thin q-commerce margins.",
                action="Investigate top returned SKUs. Consider removing problematic products from Zepto catalog.",
            ))

    return alerts
