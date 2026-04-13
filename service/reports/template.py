"""
HTML email template for weekly reports.
Uses inline CSS for email client compatibility.
"""


def render_report_html(report_data: dict, summary: str, brand_name: str = "Your Brand") -> str:
    """Render the weekly report as an inline-CSS HTML email."""
    metrics = report_data["metrics"]
    alerts = report_data["alerts"]
    wow = report_data.get("wow") or {}
    platforms = report_data["platform_connected"]

    critical = [a for a in alerts if a["severity"] == "critical"]
    warnings = [a for a in alerts if a["severity"] == "warning"]

    # Metric cards
    metric_cards = _build_metric_cards(metrics, wow)

    # Alert rows
    alert_html = _build_alert_rows(critical, warnings)

    # Connected platforms
    connected = [p for p, v in platforms.items() if v]
    platform_str = ", ".join(p.capitalize() for p in connected) if connected else "None"

    # Top actions from critical alerts
    actions_html = _build_action_items(critical, warnings)

    return f"""<!DOCTYPE html>
<html>
<head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1.0"></head>
<body style="margin:0;padding:0;background:#f4f4f5;font-family:-apple-system,BlinkMacSystemFont,'Segoe UI',Roboto,sans-serif;">
<table width="100%" cellpadding="0" cellspacing="0" style="background:#f4f4f5;padding:20px 0;">
<tr><td align="center">
<table width="600" cellpadding="0" cellspacing="0" style="background:#fff;border-radius:12px;overflow:hidden;box-shadow:0 1px 3px rgba(0,0,0,0.1);">

<!-- Header -->
<tr><td style="background:linear-gradient(135deg,#1e293b,#334155);padding:32px 40px;">
  <h1 style="margin:0;color:#fff;font-size:24px;font-weight:700;">Strobee Pulse</h1>
  <p style="margin:8px 0 0;color:#94a3b8;font-size:14px;">{brand_name} &middot; Last 7 days</p>
</td></tr>

<!-- Metrics Grid -->
<tr><td style="padding:24px 40px 16px;">
  <h2 style="margin:0 0 16px;font-size:16px;color:#475569;text-transform:uppercase;letter-spacing:0.5px;">Key Metrics</h2>
  <table width="100%" cellpadding="0" cellspacing="0">
    {metric_cards}
  </table>
</td></tr>

<!-- AI Summary -->
<tr><td style="padding:16px 40px;">
  <div style="background:#f0fdf4;border-left:4px solid #22c55e;padding:16px 20px;border-radius:0 8px 8px 0;">
    <h3 style="margin:0 0 8px;font-size:14px;color:#166534;">AI Analysis</h3>
    <p style="margin:0;font-size:14px;color:#374151;line-height:1.6;white-space:pre-line;">{_escape_html(summary)}</p>
  </div>
</td></tr>

<!-- Alerts -->
{alert_html}

<!-- Action Items -->
{actions_html}

<!-- Connected Platforms -->
<tr><td style="padding:16px 40px;">
  <p style="margin:0;font-size:12px;color:#9ca3af;">Connected: {platform_str}</p>
</td></tr>

<!-- Footer -->
<tr><td style="padding:24px 40px;background:#f8fafc;border-top:1px solid #e2e8f0;">
  <p style="margin:0;font-size:12px;color:#9ca3af;text-align:center;">
    Powered by Strobee &middot; The Pulse of Your Brand
  </p>
</td></tr>

</table>
</td></tr>
</table>
</body>
</html>"""


def _build_metric_cards(metrics: dict, wow: dict = None) -> str:
    """Build a 3x2 grid of metric cards with week-over-week changes."""
    wow = wow or {}

    cards = [
        ("Revenue", f"₹{metrics.get('total_revenue', 0):,.0f}", "#059669", wow.get("revenue")),
        ("Ad Spend", f"₹{metrics.get('total_ad_spend', 0):,.0f}", "#2563eb", wow.get("ad_spend")),
        ("Orders", f"{metrics.get('total_orders', 0):,}", "#7c3aed", wow.get("orders")),
        ("ROAS (after RTO)", f"{metrics.get('roas_after_rto', 0):.2f}" if metrics.get('roas_after_rto') else "N/A", "#dc2626" if (metrics.get('roas_after_rto') or 3) < 2 else "#059669", wow.get("roas_after_rto")),
        ("True CAC", f"₹{metrics.get('true_cac', 0):,.0f}" if metrics.get('true_cac') else "N/A", "#ea580c", wow.get("true_cac")),
        ("RTO Loss", f"₹{metrics.get('rto_loss', 0):,.0f}", "#dc2626" if metrics.get('rto_loss', 0) > 0 else "#6b7280", wow.get("rto_loss")),
    ]

    rows = []
    for i in range(0, len(cards), 3):
        row_cards = cards[i:i+3]
        cells = ""
        for label, value, color, change in row_cards:
            change_html = ""
            if change:
                pct = change["change_pct"]
                direction = change["direction"]
                # For RTO loss and CAC, down is good. For revenue/orders/ROAS, up is good.
                good_when_up = label in ("Revenue", "Orders", "True ROAS")
                is_good = (direction == "up" and good_when_up) or (direction == "down" and not good_when_up)
                arrow = "&#9650;" if direction == "up" else "&#9660;" if direction == "down" else "&#8594;"
                change_color = "#059669" if is_good else "#dc2626"
                change_html = f'<p style="margin:2px 0 0;font-size:11px;color:{change_color};">{arrow} {abs(pct)}% vs last week</p>'

            cells += f"""<td width="33%" style="padding:8px;">
  <div style="background:#f8fafc;border-radius:8px;padding:12px;text-align:center;">
    <p style="margin:0;font-size:11px;color:#6b7280;text-transform:uppercase;">{label}</p>
    <p style="margin:4px 0 0;font-size:20px;font-weight:700;color:{color};">{value}</p>
    {change_html}
  </div>
</td>"""
        rows.append(f"<tr>{cells}</tr>")

    return "\n".join(rows)


def _build_alert_rows(critical: list, warnings: list) -> str:
    """Build alert section HTML."""
    if not critical and not warnings:
        return """<tr><td style="padding:16px 40px;">
  <div style="background:#f0fdf4;padding:12px 16px;border-radius:8px;text-align:center;">
    <p style="margin:0;color:#166534;font-size:14px;">✅ No critical issues this week</p>
  </div>
</td></tr>"""

    rows = []
    if critical:
        rows.append('<tr><td style="padding:16px 40px 8px;">')
        rows.append('<h3 style="margin:0 0 8px;font-size:14px;color:#dc2626;">🚨 Critical Issues</h3>')
        for a in critical[:5]:
            rows.append(f"""<div style="background:#fef2f2;border-left:4px solid #dc2626;padding:10px 14px;margin-bottom:8px;border-radius:0 6px 6px 0;">
  <p style="margin:0;font-size:13px;font-weight:600;color:#991b1b;">{_escape_html(a['title'])}</p>
  <p style="margin:4px 0 0;font-size:12px;color:#7f1d1d;">{_escape_html(a['detail'])}</p>
</div>""")
        rows.append('</td></tr>')

    if warnings:
        rows.append('<tr><td style="padding:8px 40px;">')
        rows.append('<h3 style="margin:0 0 8px;font-size:14px;color:#d97706;">⚠️ Warnings</h3>')
        for a in warnings[:5]:
            rows.append(f"""<div style="background:#fffbeb;border-left:4px solid #d97706;padding:10px 14px;margin-bottom:8px;border-radius:0 6px 6px 0;">
  <p style="margin:0;font-size:13px;font-weight:600;color:#92400e;">{_escape_html(a['title'])}</p>
</div>""")
        rows.append('</td></tr>')

    return "\n".join(rows)


def _build_action_items(critical: list, warnings: list) -> str:
    """Build top action items from alerts."""
    all_alerts = critical + warnings
    if not all_alerts:
        return ""

    items = []
    for a in all_alerts[:3]:
        action = a.get("action", "")
        if action:
            items.append(f'<li style="margin-bottom:6px;font-size:13px;color:#374151;">{_escape_html(action)}</li>')

    if not items:
        return ""

    return f"""<tr><td style="padding:16px 40px;">
  <h3 style="margin:0 0 8px;font-size:14px;color:#1e293b;">📋 This Week's Priorities</h3>
  <ol style="margin:0;padding-left:20px;">{"".join(items)}</ol>
</td></tr>"""


def _escape_html(text: str) -> str:
    """Basic HTML escaping."""
    return (
        text.replace("&", "&amp;")
        .replace("<", "&lt;")
        .replace(">", "&gt;")
        .replace('"', "&quot;")
    )
