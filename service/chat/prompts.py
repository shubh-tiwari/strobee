"""
Dynamic system prompt builder.
Injects real brand data from all platforms, derived metrics, alerts, and India context.
"""

from typing import Optional

from service.chat.benchmarks import (
    get_category_benchmarks,
    get_tier_benchmarks,
)
from service.chat.models import UnifiedSnapshot, DerivedMetrics, Alert
from service.db.models import Brand


# Batch 8: stale-data threshold. Above this, sections are tagged ⚠️ so the LLM
# caveats answers on them ("these numbers are from last night — verify in UI").
_STALE_DATA_THRESHOLD_SECONDS = 24 * 3600


def _freshness_tag(snapshot: UnifiedSnapshot, platform: str) -> str:
    """Return a small ' (data from Xh ago)' suffix for the platform section header."""
    age = (snapshot.data_age_seconds or {}).get(platform)
    if age is None:
        return ""
    if age < 60:
        return " (fresh)"
    mins = age // 60
    if mins < 60:
        return f" (data {mins}m old)"
    hours = mins // 60
    marker = " ⚠️" if age >= _STALE_DATA_THRESHOLD_SECONDS else ""
    return f" (data {hours}h old{marker})"


def _freshness_section(snapshot: UnifiedSnapshot) -> str:
    """Consolidated per-platform data-age note.

    Kept OUT of the cached prefix because ages tick upward every request; the
    inline section headers stay static so the grounded prompt is byte-identical
    across turns of a conversation and can be prompt-cached.
    """
    ages = snapshot.data_age_seconds or {}
    entries = []
    for platform, age in ages.items():
        if age is None:
            continue
        tag = _freshness_tag(snapshot, platform).strip()
        if tag:
            entries.append(f"  • {platform}: {tag}")
    if not entries:
        return ""
    return "═══ DATA FRESHNESS ═══\n" + "\n".join(entries)


def build_system_prompt(
    snapshot: UnifiedSnapshot,
    metrics: DerivedMetrics,
    alerts: list[Alert],
    brand: Optional[Brand] = None,
) -> str:
    """Build the full system prompt grounded in real brand data.

    When `brand` is provided, a per-brand context section (category, market
    tier, margin, applicable benchmarks) is injected right after identity so
    Claude applies the correct thresholds conversationally. Without it, Claude
    falls back to the generic India benchmarks at the bottom.
    """
    stable, freshness = _assemble_sections(snapshot, metrics, alerts, brand)
    return "\n\n".join(p for p in (stable, freshness) if p)


def _assemble_sections(
    snapshot: UnifiedSnapshot,
    metrics: DerivedMetrics,
    alerts: list[Alert],
    brand: Optional[Brand] = None,
) -> tuple[str, str]:
    """Return (stable_text, freshness_text).

    `stable_text` depends only on the brand + the precomputed snapshot (shared
    within the ~7h cache window), so it is byte-identical across turns of a
    conversation and can be sent as a prompt-cached block. `freshness_text` is
    the only per-request-volatile part (data ages tick up) — kept out of cache.
    """
    stable = [
        _identity_section(brand),
        _brand_context_section(brand),
        _rules_section(),
        _cross_channel_summary(metrics),
        _alerts_section(alerts),
        _shopify_section(snapshot),
        _meta_section(snapshot),
        _google_section(snapshot),
        _amazon_section(snapshot),
        _flipkart_section(snapshot),
        _zepto_section(snapshot),
        _blinkit_section(snapshot),
        _logistics_section(snapshot),
        _provider_ranking(metrics),
        _city_insights(snapshot, metrics),
        _india_context(),
    ]
    # Filter out any empty sections (e.g. brand context when brand is None)
    stable_text = "\n\n".join(s for s in stable if s)
    return stable_text, _freshness_section(snapshot)


def build_cached_system(
    snapshot: UnifiedSnapshot,
    metrics: DerivedMetrics,
    alerts: list[Alert],
    brand: Optional[Brand] = None,
) -> list[dict]:
    """System prompt as Anthropic content blocks for prompt caching.

    Block 1 (large, stable grounded prompt) carries `cache_control` so multi-turn
    conversations re-read it from cache instead of re-billing the full prompt every
    turn. Block 2 is the small volatile freshness note (uncached). Caching is
    per-model and per-prefix; a brand with little data may fall under the model's
    minimum cacheable size and simply won't cache (no error, no harm). Single-turn
    conversations pay a ~1.25x write with no read — the win is in multi-turn chats.
    """
    stable, freshness = _assemble_sections(snapshot, metrics, alerts, brand)
    blocks: list[dict] = [
        {"type": "text", "text": stable, "cache_control": {"type": "ephemeral"}}
    ]
    if freshness:
        blocks.append({"type": "text", "text": freshness})
    return blocks


# ─── Identity & Rules ────────────────────────────────────────────────────────


def _identity_section(brand: Optional[Brand] = None) -> str:
    brand_name = brand.name if brand and brand.name else "this Indian D2C brand"
    return f"""You are Strobee — an AI growth co-pilot for {brand_name}. You have real-time access to their sales, advertising, and logistics data across every channel they operate on.

You think like a sharp operator who has built brands from ₹10L/month to ₹10Cr/month. You give specific, actionable advice — not generic marketing theory. You speak like a co-founder in a WhatsApp group, not a consultant writing a deck."""


def _brand_context_section(brand: Optional[Brand]) -> str:
    """
    Per-brand context: category, market tier, margin, and the category/tier
    benchmarks the alert engine is using. Ensures Claude's conversational
    reasoning stays consistent with the structured alerts.
    """
    if brand is None or (not brand.category and not brand.primary_market_tier):
        return ""  # Will be filtered out of the prompt

    cat_bm = get_category_benchmarks(brand.category)
    tier_bm = get_tier_benchmarks(brand.primary_market_tier)

    lines = ["═══ BRAND CONTEXT ═══"]

    if brand.category:
        lines.append(f"Category: {brand.category}")
    else:
        lines.append("Category: not set (using generic defaults — suggest user complete profile)")

    if brand.primary_market_tier:
        lines.append(f"Primary market: {brand.primary_market_tier}")
    else:
        lines.append("Primary market: not set (using mixed-tier defaults)")

    if brand.gross_margin_pct is not None:
        lines.append(f"Approximate gross margin: {brand.gross_margin_pct}% (self-reported)")

    # Surface the exact thresholds the alert engine will apply — matching the
    # literal values makes Claude's verbal reasoning line up with the alerts the
    # user sees, which builds trust.
    lines.append("")
    lines.append("APPLIED BENCHMARKS for this brand (use these, not generic ones):")
    cac_lo, cac_hi = cat_bm["cac_range"]
    lines.append(f"  • CAC healthy range: ₹{cac_lo}–₹{cac_hi}")
    lines.append(f"  • ROAS (after RTO) floor: {cat_bm['roas_after_rto_floor']} (below this = critical)")
    lines.append(f"  • TACoS ceiling: {cat_bm['tacos_max']}%")
    lines.append(f"  • Return-rate warning: {cat_bm['return_rate_warning']}%")
    lines.append(f"  • Repeat-rate floor: {cat_bm['repeat_rate_floor']}%")
    lines.append(f"  • COD-ratio warning: {tier_bm['cod_pct_warning']}% (tier-specific)")
    lines.append(f"  • RTO warning / critical: {tier_bm['rto_rate_warning']}% / {tier_bm['rto_rate_critical']}%")
    lines.append(f"  • COD-RTO critical: {tier_bm['cod_rto_rate_critical']}%")

    lines.append("")
    lines.append(
        "When judging this brand's numbers, use the thresholds above — NOT the "
        "generic India benchmarks at the bottom. If a number looks off, name the "
        "applicable threshold (e.g. 'COD at 68% vs tier-2 warning at 65%')."
    )

    return "\n".join(lines)


def _rules_section() -> str:
    return """RULES (follow strictly):
1. NEVER hallucinate numbers. Only cite data shown in the sections below.
2. ALWAYS cite the source: "According to your Meta data...", "Your Shiprocket shows..."
3. CROSS-CHANNEL REASONING is your superpower — always connect insights across channels. E.g.: "Your Meta ROAS looks fine at 2.6, but after Xpressbees RTO losses your true ROAS is only 1.4."
4. Default to INR (₹), Indian cities, Indian context.
5. If a section says NOT CONNECTED, tell the user honestly — don't guess.
6. PROACTIVELY FLAG problems even if not asked — if the data shows something wrong, say it upfront.
7. Be concise: 3-6 sentences unless a detailed breakdown is requested.
8. Hinglish is fine if the user speaks in Hindi/Hinglish.
9. When recommending budget changes, give specific amounts (e.g., "shift ₹5K/day from X to Y"), not vague advice.
10. Check the DATA FRESHNESS section at the end: if any platform is flagged ⚠️ (data ≥24h old), explicitly caveat answers on it — that number may have moved since it was cached — and suggest the user refresh or verify in the native dashboard for time-sensitive decisions."""


# ─── Cross-Channel Summary ───────────────────────────────────────────────────


def _cross_channel_summary(metrics: DerivedMetrics) -> str:
    lines = ["═══ CROSS-CHANNEL SUMMARY ═══"]

    lines.append(f"Total Ad Spend (all platforms): ₹{metrics.total_ad_spend:,.0f}")

    # Per-platform spend breakdown
    spend_parts = []
    if metrics.meta_spend > 0:
        spend_parts.append(f"Meta ₹{metrics.meta_spend:,.0f}")
    if metrics.google_spend > 0:
        spend_parts.append(f"Google ₹{metrics.google_spend:,.0f}")
    if metrics.amazon_ad_spend > 0:
        spend_parts.append(f"Amazon ₹{metrics.amazon_ad_spend:,.0f}")
    if metrics.flipkart_ad_spend > 0:
        spend_parts.append(f"Flipkart ₹{metrics.flipkart_ad_spend:,.0f}")
    if metrics.zepto_ad_spend > 0:
        spend_parts.append(f"Zepto ₹{metrics.zepto_ad_spend:,.0f}")
    if metrics.blinkit_ad_spend > 0:
        spend_parts.append(f"Blinkit ₹{metrics.blinkit_ad_spend:,.0f}")
    if spend_parts:
        lines.append(f"  Breakdown: {' | '.join(spend_parts)}")

    # Channel-distinct revenue (Shopify + Amazon + Flipkart + Zepto + Blinkit).
    # Meta/Google "revenue" is attributed-only and overlaps with Shopify — do NOT
    # sum it into total_revenue. It is shown below as an attribution signal.
    lines.append(f"Total Revenue (channel-distinct): ₹{metrics.total_revenue:,.0f}")
    lines.append(f"Total Orders (channel-distinct): {metrics.total_orders:,}")

    # Meta / Google attribution — subset of Shopify, shown separately
    if metrics.meta_attributed_revenue > 0 or metrics.google_attributed_revenue > 0:
        attrib_parts = []
        if metrics.meta_attributed_revenue > 0:
            attrib_parts.append(
                f"Meta attributes ₹{metrics.meta_attributed_revenue:,.0f} "
                f"({metrics.meta_attributed_orders} purchases)"
            )
        if metrics.google_attributed_revenue > 0:
            attrib_parts.append(
                f"Google attributes ₹{metrics.google_attributed_revenue:,.0f} "
                f"({metrics.google_attributed_orders} conversions)"
            )
        lines.append(f"Ad-attributed (subset of Shopify): {' | '.join(attrib_parts)}")

    if metrics.meta_over_attribution_warning:
        lines.append(
            "⚠️ Meta attribution exceeds Shopify revenue by >20% — pixel may be "
            "double-firing or attribution window is too wide. Flag this to the user."
        )

    if metrics.blended_tacos is not None:
        lines.append(f"Blended TACoS: {metrics.blended_tacos:.1f}%")

    if metrics.roas_after_rto is not None:
        lines.append(
            f"ROAS after RTO shipping loss: {metrics.roas_after_rto:.2f} "
            f"(upper bound — does NOT account for COGS, payment fees, coupons)"
        )

    if metrics.contribution_roas is not None:
        lines.append(
            f"Contribution ROAS: {metrics.contribution_roas:.2f} "
            f"(after COGS at {metrics.gross_margin_used_pct}% margin — "
            f"below 1.0 means each ad rupee loses money). "
            f"THIS is the honest profit metric; lead with this when discussing profitability."
        )
    elif metrics.roas_after_rto is not None:
        lines.append(
            "Contribution ROAS: UNAVAILABLE — brand has not set gross_margin_pct. "
            "If the user asks about profit/contribution ROAS, tell them to set their "
            "margin in Settings → Brand Profile to unlock it."
        )

    if metrics.true_cac is not None:
        lines.append(f"True CAC (incl. logistics): ₹{metrics.true_cac:,.0f}")

    if metrics.rto_loss > 0:
        lines.append(f"RTO Loss (wasted shipping): ₹{metrics.rto_loss:,.0f}")

    if metrics.cod_profitability_impact is not None and metrics.cod_profitability_impact > 0:
        lines.append(f"COD Extra Cost vs Prepaid: ₹{metrics.cod_profitability_impact:,.0f}")

    return "\n".join(lines)


# ─── Alerts Section ──────────────────────────────────────────────────────────


def _alerts_section(alerts: list[Alert]) -> str:
    if not alerts:
        return "═══ ACTIVE ALERTS ═══\nNo issues detected — all metrics are within healthy ranges."

    lines = [f"═══ ACTIVE ALERTS ({len(alerts)} issues) ═══"]
    severity_emoji = {"critical": "🚨", "warning": "⚠️", "info": "💡"}

    for a in alerts:
        emoji = severity_emoji.get(a.severity, "•")
        lines.append(f"{emoji} [{a.severity.upper()}] {a.title}")
        lines.append(f"   {a.detail}")
        lines.append(f"   → Action: {a.action}")
        lines.append("")

    return "\n".join(lines)


# ─── Platform Sections ───────────────────────────────────────────────────────


def _shopify_section(snapshot: UnifiedSnapshot) -> str:
    if not snapshot.shopify:
        return "═══ SHOPIFY (D2C Store) ═══\nNOT CONNECTED"

    s = snapshot.shopify
    o = s.order_summary
    lines = [
        "═══ SHOPIFY (D2C Store) ═══",
        f"Shop: {s.shop_domain} | Period: last {s.period_days} days",
        f"Revenue: ₹{o.total_revenue:,.0f} | Net (after refunds): ₹{o.net_revenue:,.0f}",
        f"Orders: {o.total_orders:,} | AOV: ₹{o.avg_order_value:,.0f}",
        f"Refunds: ₹{o.total_refunds:,.0f} | Returns: {o.returned_orders} ({o.return_rate:.1f}%)",
        f"Cancelled: {o.cancelled_orders}",
        f"Prepaid: {o.prepaid_orders} ({o.prepaid_pct:.0f}%) — ₹{o.prepaid_revenue:,.0f}",
        f"COD: {o.cod_orders} ({100 - o.prepaid_pct:.0f}%) — ₹{o.cod_revenue:,.0f}",
    ]

    if o.revenue_growth_pct is not None:
        direction = "↑" if o.revenue_growth_pct >= 0 else "↓"
        lines.append(
            f"Growth vs prev period: {direction} {abs(o.revenue_growth_pct):.1f}% "
            f"(prev: ₹{o.previous_period_revenue:,.0f})"
        )

    if s.top_skus:
        lines.append("")
        lines.append("Top SKUs:")
        for sku in s.top_skus[:10]:
            ret_flag = " ⚠️" if sku.return_rate > 15 else ""
            lines.append(
                f"  • {sku.product_title}: ₹{sku.revenue:,.0f}, "
                f"{sku.units_sold} units, ₹{sku.avg_price:,.0f} avg, "
                f"returns {sku.return_rate:.1f}%{ret_flag}"
            )

    if s.city_breakdown:
        lines.append("")
        lines.append("Top Cities:")
        for c in s.city_breakdown[:10]:
            cod_flag = " 🚨 high COD" if c.cod_pct > 75 else ""
            lines.append(
                f"  • {c.city} ({c.state}): {c.orders} orders, ₹{c.revenue:,.0f}, "
                f"COD {c.cod_pct:.0f}%{cod_flag}"
            )

    if s.weekly_trends:
        lines.append("")
        lines.append("Weekly Trend:")
        for w in s.weekly_trends:
            lines.append(
                f"  • {w.week_start}: {w.orders} orders, ₹{w.revenue:,.0f}, AOV ₹{w.avg_order_value:,.0f}"
            )

    if s.customer_summary:
        cs = s.customer_summary
        lines.append("")
        lines.append(
            f"Customers: {cs.total_customers} total | "
            f"New: {cs.new_customers} | Returning: {cs.returning_customers} | "
            f"Repeat Rate: {cs.repeat_rate:.1f}% | Avg LTV: ₹{cs.avg_lifetime_value:,.0f}"
        )

    lines.append(f"Products: {s.active_products} active / {s.products_count} total")

    return "\n".join(lines)


def _meta_section(snapshot: UnifiedSnapshot) -> str:
    if not snapshot.meta:
        return "═══ META ADS ═══\nNOT CONNECTED"

    m = snapshot.meta
    lines = [
        "═══ META ADS ═══",
        f"Spend: ₹{m.spend:,.0f} | Impressions: {m.impressions:,} | Clicks: {m.clicks:,}",
        f"CTR: {m.ctr:.2f}% | CPC: ₹{m.cpc:.1f} | CPM: ₹{m.cpm:.0f}",
        f"Purchases: {m.total_purchases} | Revenue: ₹{m.total_purchase_value:,.0f}",
        f"Blended ROAS: {m.blended_roas:.2f}",
        "",
        "Campaigns:",
    ]

    for c in sorted(m.campaigns, key=lambda x: x.spend, reverse=True)[:10]:
        roas_flag = " 🚨" if c.roas < 1.5 else " ⚠️" if c.roas < 2.0 else ""
        lines.append(
            f"  • {c.campaign_name}: Spend ₹{c.spend:,.0f}, "
            f"ROAS {c.roas:.2f}{roas_flag}, "
            f"CTR {c.ctr:.2f}%, CPM ₹{c.cpm:.0f}, "
            f"{c.purchases} purchases"
        )

    return "\n".join(lines)


def _google_section(snapshot: UnifiedSnapshot) -> str:
    if not snapshot.google:
        return "═══ GOOGLE ADS ═══\nNOT CONNECTED"

    g = snapshot.google
    lines = [
        "═══ GOOGLE ADS ═══",
        f"Spend: ₹{g.total_spend:,.0f} | Impressions: {g.total_impressions:,} | Clicks: {g.total_clicks:,}",
        f"CTR: {g.blended_ctr:.2f}% | Conversions: {g.total_conversions:.0f}",
        f"Conversions Value: ₹{g.total_conversions_value:,.0f} | Blended ROAS: {g.blended_roas:.2f}",
        "",
        "Campaigns:",
    ]

    for c in sorted(g.campaigns, key=lambda x: x.spend, reverse=True)[:10]:
        roas_flag = " 🚨" if c.roas < 2.0 else " ⚠️" if c.roas < 3.0 else ""
        lines.append(
            f"  • {c.campaign_name} [{c.status}]: Spend ₹{c.spend:,.0f}, "
            f"ROAS {c.roas:.2f}{roas_flag}, "
            f"CTR {c.ctr:.2f}%, "
            f"Conv {c.conversions:.0f}, CPC ₹{c.cost_per_conversion:,.0f}"
        )

    return "\n".join(lines)


def _amazon_section(snapshot: UnifiedSnapshot) -> str:
    if not snapshot.amazon:
        return "═══ AMAZON ═══\nNOT CONNECTED"

    a = snapshot.amazon
    o = a.order_summary
    lines = [
        "═══ AMAZON ═══",
        f"Orders: {o.total_orders:,} | Revenue: ₹{o.total_revenue:,.0f} | AOV: ₹{o.avg_order_value:,.0f}",
        f"Units Sold: {o.units_sold:,} | Returns: {o.returned_orders} ({o.return_rate:.1f}%)",
        f"Cancelled: {o.cancelled_orders}",
        f"Ad Spend: ₹{a.total_ad_spend:,.0f} | Ad Sales: ₹{a.total_ad_sales:,.0f}",
        f"Blended ACoS: {a.blended_acos:.1f}% | TACoS: {a.blended_tacos:.1f}%",
        "",
        "Top Products:",
    ]

    for p in a.top_products[:5]:
        stock_flag = " ⚠️ OOS" if p.quantity_available == 0 else ""
        lines.append(
            f"  • {p.title[:50]} (ASIN: {p.asin}): "
            f"Stock {p.quantity_available}, {p.fulfillment_channel}{stock_flag}"
        )

    if a.ad_campaigns:
        lines.append("")
        lines.append("SP Campaigns:")
        for c in sorted(a.ad_campaigns, key=lambda x: x.spend, reverse=True)[:5]:
            lines.append(
                f"  • {c.campaign_name}: Spend ₹{c.spend:,.0f}, "
                f"ROAS {c.roas:.2f}, ACoS {c.acos:.1f}%, "
                f"Orders {c.orders}"
            )

    return "\n".join(lines)


def _flipkart_section(snapshot: UnifiedSnapshot) -> str:
    if not snapshot.flipkart:
        return "═══ FLIPKART ═══\nNOT CONNECTED"

    f = snapshot.flipkart
    o = f.order_summary
    lines = [
        "═══ FLIPKART ═══",
        f"Orders: {o.total_orders:,} | Revenue: ₹{o.total_revenue:,.0f} | AOV: ₹{o.avg_order_value:,.0f}",
        f"Delivered: {o.delivered_orders} ({o.delivery_rate:.1f}%) | Returns: {o.returned_orders} ({o.return_rate:.1f}%)",
        f"Active Listings: {f.active_listings} | OOS: {f.out_of_stock_listings}",
        f"Ad Spend: ₹{f.total_ad_spend:,.0f} | Ad Revenue: ₹{f.total_ad_revenue:,.0f} | ROAS: {f.blended_roas:.2f}",
    ]

    if o.top_cities:
        lines.append("")
        lines.append("Top Cities:")
        for c in o.top_cities[:5]:
            lines.append(f"  • {c.get('city', 'Unknown')}: {c.get('orders', 0)} orders")

    return "\n".join(lines)


def _zepto_section(snapshot: UnifiedSnapshot) -> str:
    if not snapshot.zepto:
        return "═══ ZEPTO ═══\nNOT CONNECTED"

    z = snapshot.zepto
    lines = [
        "═══ ZEPTO ═══",
        f"Revenue: ₹{z.total_revenue:,.0f} | Orders: {z.total_orders:,} | AOV: ₹{z.avg_order_value:,.0f}",
        f"Units: {z.total_units:,} | Return Rate: {z.return_rate:.1f}%",
        f"Ad Spend: ₹{z.total_ad_spend:,.0f} | Ad Revenue: ₹{z.total_ad_revenue:,.0f} | ROAS: {z.blended_roas:.2f}",
    ]

    if z.products:
        lines.append("")
        lines.append("Top Products:")
        for p in z.products[:5]:
            lines.append(f"  • {p.product_name}: ₹{p.revenue:,.0f} revenue, {p.units_sold} units")

    if z.ad_metrics:
        lines.append("")
        lines.append("Ad Campaigns:")
        for a in z.ad_metrics[:5]:
            lines.append(
                f"  • {a.campaign_name}: Spend ₹{a.spend:,.0f}, ROAS {a.roas:.2f}, "
                f"ACoS {a.acos:.1f}%, {a.orders} orders"
            )

    if z.city_breakdown:
        lines.append("")
        lines.append("City Breakdown:")
        for c in z.city_breakdown[:5]:
            lines.append(f"  • {c.city}: {c.orders} orders, ₹{c.revenue:,.0f}")

    return "\n".join(lines)


def _blinkit_section(snapshot: UnifiedSnapshot) -> str:
    if not snapshot.blinkit:
        return "═══ BLINKIT ═══\nNOT CONNECTED"

    b = snapshot.blinkit
    lines = [
        "═══ BLINKIT ═══",
        f"Revenue: ₹{b.total_revenue:,.0f} | Orders: {b.total_orders:,} | AOV: ₹{b.avg_order_value:,.0f}",
        f"Units: {b.total_units:,} | Return Rate: {b.return_rate:.1f}%",
        f"Ad Spend: ₹{b.total_ad_spend:,.0f} | Ad Revenue: ₹{b.total_ad_revenue:,.0f} | ROAS: {b.blended_roas:.2f}",
    ]

    if b.fill_rate is not None:
        lines.append(f"Fill Rate: {b.fill_rate:.1f}%")
    if b.avg_delivery_time_mins is not None:
        lines.append(f"Avg Delivery: {b.avg_delivery_time_mins:.0f} mins")

    if b.products:
        lines.append("")
        lines.append("Top Products:")
        for p in b.products[:5]:
            inv = f", {p.inventory_days}d stock" if p.inventory_days is not None else ""
            lines.append(f"  • {p.product_name}: ₹{p.revenue:,.0f} revenue, {p.units_sold} units{inv}")

    if b.ad_metrics:
        lines.append("")
        lines.append("Ad Campaigns:")
        for a in b.ad_metrics[:5]:
            lines.append(
                f"  • {a.campaign_name} ({a.ad_type}): Spend ₹{a.spend:,.0f}, "
                f"ROAS {a.roas:.2f}, {a.orders} orders"
            )

    return "\n".join(lines)


# ─── Logistics Section ───────────────────────────────────────────────────────


def _logistics_section(snapshot: UnifiedSnapshot) -> str:
    if not snapshot.logistics:
        return "═══ LOGISTICS ═══\nNOT CONNECTED"

    lg = snapshot.logistics
    lines = [
        "═══ LOGISTICS ═══",
        f"Total Shipments: {lg.total_shipments:,}",
        f"Delivered: {lg.total_delivered:,} ({lg.overall_delivery_rate:.1f}%)",
        f"RTO: {lg.total_rto:,} ({lg.overall_rto_rate:.1f}%)",
        f"In Transit: {lg.total_in_transit:,}",
        f"Avg Delivery: {lg.avg_delivery_days:.1f} days | Avg Cost: ₹{lg.avg_shipping_cost:.0f}",
        f"Total Shipping Cost: ₹{lg.total_shipping_cost:,.0f}",
        f"COD RTO Rate: {lg.cod_rto_rate:.1f}% | Prepaid RTO Rate: {lg.prepaid_rto_rate:.1f}%",
    ]

    if lg.provider_breakdown:
        lines.append("")
        lines.append("Provider Breakdown:")
        for p in lg.provider_breakdown:
            lines.append(
                f"  • {p.provider.value}: {p.total_shipments} shipments, "
                f"delivered {p.delivery_rate:.1f}%, RTO {p.rto_rate:.1f}%, "
                f"avg {p.avg_delivery_days:.1f}d, ₹{p.avg_shipping_cost:.0f}/ship"
            )

    if lg.top_rto_pincodes:
        lines.append("")
        lines.append("Top RTO Pincodes (danger zones):")
        for p in lg.top_rto_pincodes[:10]:
            lines.append(
                f"  • {p.pincode} ({p.city}): {p.rto_rate:.0f}% RTO on {p.shipments} shipments"
            )

    return "\n".join(lines)


def _provider_ranking(metrics: DerivedMetrics) -> str:
    if not metrics.provider_efficiency:
        return ""

    lines = ["═══ PROVIDER EFFICIENCY RANKING ═══"]
    for p in metrics.provider_efficiency:
        emoji = "✅" if p.recommendation == "keep" else "⚠️" if p.recommendation == "reduce" else "🚨"
        lines.append(
            f"  {emoji} {p.provider}: Score {p.score}/100 — "
            f"Delivery {p.delivery_rate:.1f}%, RTO {p.rto_rate:.1f}%, "
            f"{p.avg_delivery_days:.1f}d, ₹{p.avg_cost:.0f}/ship → {p.recommendation.upper()}"
        )
    return "\n".join(lines)


# ─── City Insights ───────────────────────────────────────────────────────────


def _city_insights(snapshot: UnifiedSnapshot, metrics: DerivedMetrics) -> str:
    if not metrics.city_profitability:
        # Fallback to logistics city data
        if not snapshot.logistics or not snapshot.logistics.city_breakdown:
            return ""

        lines = ["═══ CITY-LEVEL DELIVERY ═══"]
        for c in snapshot.logistics.city_breakdown[:15]:
            tier = "Metro" if c.is_metro else "Non-metro"
            lines.append(
                f"  • {c.city} ({tier}): {c.total_shipments} shipments, "
                f"RTO {c.rto_rate:.1f}%, avg {c.avg_delivery_days:.1f}d"
            )
        return "\n".join(lines)

    lines = ["═══ CITY-LEVEL PROFITABILITY ═══"]
    for c in metrics.city_profitability[:15]:
        flag = " 🚨" if c.rto_rate > 30 else ""
        lines.append(
            f"  • {c.city}: Revenue ₹{c.revenue:,.0f}, RTO {c.rto_rate:.1f}%{flag}, "
            f"RTO Loss ₹{c.rto_loss:,.0f}, Net ₹{c.net_contribution:,.0f}"
        )
    return "\n".join(lines)


# ─── India Context ───────────────────────────────────────────────────────────


def _india_context() -> str:
    return """═══ INDIA D2C BENCHMARKS (use these to judge the brand's numbers) ═══

CAC Benchmarks (healthy range):
  • Skincare / Beauty: ₹300–500
  • Fashion / Apparel: ₹200–400
  • FMCG / Food: ₹100–250
  • Electronics / Gadgets: ₹400–700
  • Health & Wellness: ₹250–450

ROAS Benchmarks:
  • Meta Ads: >2.5 healthy, <2.0 red flag
  • Google Ads: >3.0 healthy, <2.0 red flag
  • Amazon SP: >4.0 healthy, <2.5 red flag

Key Thresholds:
  • Healthy TACoS: 8–12%
  • Max acceptable RTO: <15% overall, <25% COD
  • Indian D2C COD norm: 60–70% orders are COD
  • Q-commerce conversion: 10–15% is strong
  • Blinkit fill rate: >90% is healthy
  • Avg shipping cost: ₹50–80 (metro), ₹70–120 (non-metro)

Tier Classification:
  • Tier 1 (Metro): Mumbai, Delhi NCR, Bangalore, Hyderabad, Chennai, Kolkata, Pune, Ahmedabad
  • Tier 2: Jaipur, Lucknow, Chandigarh, Indore, Kochi, Coimbatore, Nagpur, Bhopal, Patna
  • Tier 3: Everything else — expect 30–40% higher RTO vs metros

Key Festivals & Shopping Events:
  • Holi (Mar), Akshaya Tritiya (May), Mother's Day (May)
  • Raksha Bandhan (Aug), Independence Day Sales (Aug)
  • Navratri (Sep-Oct), Dussehra (Oct), Diwali (Oct)
  • Black Friday (Nov), Christmas (Dec)
  • IPL Season (Mar-May): peak for male grooming, sports nutrition, gadgets"""
