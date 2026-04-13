"""
Weekly report generator.
Reuses the existing aggregator, metrics, and alerts pipeline.
Calls Claude Haiku once for a narrative summary, then renders HTML.
Includes week-over-week comparison when previous report exists.
"""

import logging
from typing import Optional

from anthropic import AsyncAnthropic
from sqlalchemy.ext.asyncio import AsyncSession

from service.config import get_settings
from service.chat.aggregator import fetch_unified_snapshot, load_prev_unified_snapshot
from service.chat.metrics import compute_derived_metrics
from service.chat.recommendations import generate_alerts
from service.db.crud import get_brand_by_id
from service.reports.template import render_report_html

logger = logging.getLogger("strobee.reports")


async def generate_weekly_report(
    brand_id: str, brand_name: str, db: AsyncSession,
    prev_metrics: Optional[dict] = None,
) -> dict:
    """
    Generate a weekly report for a brand.

    Args:
        prev_metrics: metrics dict from last week's report (for WoW comparison)

    Returns: {"report_data": dict, "summary": str, "html": str}
    """
    # 1-3. Reuse existing pipeline (brand passed for category/tier-aware thresholds,
    # prev_snapshot for WoW fatigue alerts).
    brand = await get_brand_by_id(db, brand_id)
    snapshot = await fetch_unified_snapshot(brand_id, 7, db)
    prev_snapshot = await load_prev_unified_snapshot(brand_id, db, days_ago=7)
    metrics = compute_derived_metrics(snapshot, brand=brand)
    alerts = generate_alerts(
        snapshot, metrics, brand=brand, prev_snapshot=prev_snapshot,
    )

    # 4. Compute week-over-week changes
    wow = _compute_wow(metrics, prev_metrics) if prev_metrics else None

    # 5. Build structured report data
    report_data = {
        "metrics": metrics.model_dump(),
        "alerts": [a.model_dump() for a in alerts],
        "wow": wow,
        "platform_connected": {
            "shopify": snapshot.shopify is not None,
            "meta": snapshot.meta is not None,
            "google": snapshot.google is not None,
            "amazon": snapshot.amazon is not None,
            "flipkart": snapshot.flipkart is not None,
            "zepto": snapshot.zepto is not None,
            "blinkit": snapshot.blinkit is not None,
            "logistics": snapshot.logistics is not None,
        },
    }

    # 6. Generate narrative summary using Haiku
    summary = await _generate_summary(metrics, alerts, wow)

    # 7. Render HTML
    html = render_report_html(report_data, summary, brand_name)

    return {"report_data": report_data, "summary": summary, "html": html}


def _compute_wow(current, prev: dict) -> dict:
    """Compute week-over-week changes between current metrics and previous report's metrics."""
    changes = {}

    comparisons = [
        ("total_revenue", "revenue"),
        ("total_ad_spend", "ad_spend"),
        ("total_orders", "orders"),
        ("roas_after_rto", "roas_after_rto"),
        ("true_cac", "true_cac"),
        ("blended_tacos", "tacos"),
        ("rto_loss", "rto_loss"),
    ]

    for metric_key, label in comparisons:
        curr_val = getattr(current, metric_key, None) if hasattr(current, metric_key) else None
        prev_val = prev.get(metric_key)

        if curr_val is not None and prev_val is not None and prev_val != 0:
            pct_change = ((curr_val - prev_val) / abs(prev_val)) * 100
            changes[label] = {
                "current": curr_val,
                "previous": prev_val,
                "change_pct": round(pct_change, 1),
                "direction": "up" if pct_change > 0 else "down" if pct_change < 0 else "flat",
            }

    return changes


async def _generate_summary(metrics, alerts, wow: Optional[dict] = None) -> str:
    """Call Claude Haiku to generate a concise weekly narrative with WoW comparison."""
    settings = get_settings()

    if not settings.anthropic_api_key:
        return "Report summary unavailable — API key not configured."

    anthropic = AsyncAnthropic(api_key=settings.anthropic_api_key)

    critical_alerts = [a for a in alerts if a.severity == "critical"]
    warning_alerts = [a for a in alerts if a.severity == "warning"]

    # Build WoW section
    wow_section = ""
    if wow:
        wow_lines = []
        for label, data in wow.items():
            arrow = "↑" if data["direction"] == "up" else "↓" if data["direction"] == "down" else "→"
            wow_lines.append(f"- {label}: {arrow} {abs(data['change_pct'])}% (was {data['previous']}, now {data['current']})")
        wow_section = f"""
Week-over-Week Changes:
{chr(10).join(wow_lines)}

IMPORTANT: Lead with the biggest changes. If something improved, celebrate briefly.
If something declined, diagnose why and suggest fixes. Reference last week's numbers."""

    prompt = f"""Write a concise weekly performance summary for an Indian D2C brand founder.
3-5 short paragraphs. Be direct and actionable like a co-founder, not a consultant.

Key Numbers This Week:
- Revenue: ₹{metrics.total_revenue:,.0f}
- Ad Spend: ₹{metrics.total_ad_spend:,.0f}
- ROAS after RTO shipping loss: {metrics.roas_after_rto if metrics.roas_after_rto else 'N/A'} (NOT contribution-margin ROAS)
- True CAC (incl logistics): {f'₹{metrics.true_cac:,.0f}' if metrics.true_cac else 'N/A'}
- TACoS: {f'{metrics.blended_tacos:.1f}%' if metrics.blended_tacos else 'N/A'}
- RTO Loss: ₹{metrics.rto_loss:,.0f}
- Orders: {metrics.total_orders}
{wow_section}
Critical Issues ({len(critical_alerts)}):
{chr(10).join(f'- {a.title}: {a.detail}' for a in critical_alerts[:5]) or '- None'}

Warnings ({len(warning_alerts)}):
{chr(10).join(f'- {a.title}' for a in warning_alerts[:5]) or '- None'}

Rules:
- Use ₹ for all amounts
- Mention specific numbers, not vague statements
- If week-over-week data is available, ALWAYS compare: "Revenue up 12% from ₹3.8L to ₹4.2L"
- End with 2-3 concrete priorities for next week
- If there are critical issues, lead with those
- Keep it under 200 words"""

    try:
        response = await anthropic.messages.create(
            model=settings.haiku_model,
            max_tokens=1024,
            messages=[{"role": "user", "content": prompt}],
        )
        return response.content[0].text
    except Exception as e:
        logger.error(f"Summary generation failed: {e}")
        return _fallback_summary(metrics, critical_alerts, wow)


def _fallback_summary(metrics, critical_alerts: list, wow: Optional[dict] = None) -> str:
    """Generate a basic summary without LLM if API fails."""
    parts = [f"This week: ₹{metrics.total_revenue:,.0f} revenue from {metrics.total_orders:,} orders."]

    if wow and "revenue" in wow:
        d = wow["revenue"]
        arrow = "↑" if d["direction"] == "up" else "↓"
        parts.append(f"Revenue {arrow} {abs(d['change_pct'])}% vs last week.")

    if metrics.total_ad_spend > 0:
        parts.append(f"Ad spend: ₹{metrics.total_ad_spend:,.0f}.")
    if metrics.roas_after_rto is not None:
        parts.append(f"ROAS after RTO: {metrics.roas_after_rto:.2f}.")
    if metrics.rto_loss > 0:
        parts.append(f"RTO loss: ₹{metrics.rto_loss:,.0f}.")

    if critical_alerts:
        parts.append(f"\n{len(critical_alerts)} critical issue(s) need attention:")
        for a in critical_alerts[:3]:
            parts.append(f"- {a.title}")

    return " ".join(parts)
