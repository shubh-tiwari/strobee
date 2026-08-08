"""
Attribution Analyst — employee #1.

Owns the Shopify ↔ Meta attribution truth: reported ROAS vs. true ROAS after
RTO and COGS, over/under-attribution, and CAPI/dedup health signals. This is
the product's wedge ("your Meta ROAS looks fine at 2.6, but after RTO your true
ROAS is 1.4").

Design (rung 1 of the agent architecture):
  1. `compute_attribution_report()` — PURE, deterministic. Reads the already-
     computed UnifiedSnapshot + DerivedMetrics (no new external calls, no writes)
     and extracts the attribution facts + health signals. These numbers are code,
     not the model — the model never invents them.
  2. `run_attribution_analyst()` — a focused reasoning pass (Opus) that turns the
     report into a sharp co-founder finding + one recommendation. If Shopify+Meta
     aren't both connected, it short-circuits deterministically with no LLM call.

Kept intentionally free of tool-use / MCP transport for v1: the facts are already
in-process, so the "attribution toolset" is just these pure functions. It graduates
to real MCP tools when the CoS needs to pull them live across employees.
"""

from typing import Optional

from anthropic import AsyncAnthropic
from pydantic import BaseModel

from service.config import get_settings
from service.chat.models import UnifiedSnapshot, DerivedMetrics
from service.db.models import Brand
from service.agents.base import EmployeeFinding, split_headline


# ─── Structured output ───────────────────────────────────────────────────────


class AttributionReport(BaseModel):
    """Deterministic attribution facts — computed, never model-generated."""

    connected: bool  # both Shopify and Meta present
    shopify_net_revenue: Optional[float] = None
    shopify_orders: Optional[int] = None
    meta_spend: float = 0.0
    meta_attributed_revenue: float = 0.0
    meta_attributed_orders: int = 0
    # Share of Shopify net revenue that Meta claims to have driven. >100% is a
    # hard over-attribution signal (Meta can't drive more revenue than the store made).
    meta_revenue_share_pct: Optional[float] = None
    over_attribution: bool = False
    # The "true ROAS collapse" chain — reported → after RTO → after COGS.
    reported_roas: Optional[float] = None
    roas_after_rto: Optional[float] = None
    contribution_roas: Optional[float] = None
    rto_rate: Optional[float] = None
    # Plain-English health flags derived from the numbers above.
    signals: list[str] = []


class AttributionAnalysis(BaseModel):
    """What the Attribution Analyst employee returns."""

    report: AttributionReport
    headline: str  # the one-line standup entry
    finding: str  # the co-founder detail + recommendation (markdown)
    model: str  # which model produced the finding ("deterministic" if no LLM ran)


# ─── Step 1: deterministic report ─────────────────────────────────────────────


def compute_attribution_report(
    snapshot: UnifiedSnapshot, metrics: DerivedMetrics
) -> AttributionReport:
    """Extract attribution facts + health signals from already-computed data."""
    shop = snapshot.shopify
    meta = snapshot.meta
    connected = shop is not None and meta is not None

    shop_net = shop.order_summary.net_revenue if shop else None
    shop_orders = shop.order_summary.total_orders if shop else None

    meta_spend = metrics.meta_spend or (meta.spend if meta else 0.0)
    meta_rev = metrics.meta_attributed_revenue
    meta_orders = metrics.meta_attributed_orders
    reported_roas = meta.blended_roas if meta else None

    rev_share = None
    if shop_net and shop_net > 0:
        rev_share = meta_rev / shop_net * 100

    rto_rate = snapshot.logistics.overall_rto_rate if snapshot.logistics else None

    signals: list[str] = []
    if connected:
        if metrics.meta_over_attribution_warning:
            signals.append(
                "OVER-ATTRIBUTION: Meta claims more revenue than Shopify recorded — the "
                "pixel is likely double-firing or the attribution window is too wide. This "
                "is a CAPI/dedup problem that inflates your reported ROAS."
            )
        if (
            reported_roas is not None
            and metrics.roas_after_rto is not None
            and reported_roas - metrics.roas_after_rto >= 0.3
        ):
            signals.append(
                f"ROAS COLLAPSE: reported {reported_roas:.2f} falls to "
                f"{metrics.roas_after_rto:.2f} once RTO shipping loss is netted out."
            )
        if metrics.contribution_roas is not None and metrics.contribution_roas < 1.0:
            signals.append(
                f"UNPROFITABLE: contribution ROAS {metrics.contribution_roas:.2f} (<1.0) — "
                f"each ad rupee loses money after COGS + RTO."
            )
        if metrics.contribution_roas is None:
            signals.append(
                "Contribution ROAS unavailable — brand hasn't set gross margin, so true "
                "profitability can't be computed. Prompt them to set it."
            )
        if snapshot.logistics is None:
            signals.append(
                "No logistics connected — true ROAS after RTO can't be verified. Connect "
                "Shiprocket/ClickPost to close the loop."
            )
        # Honest boundary: the exact pixel-vs-server dedupe rate / EMQ that quantifies
        # *missing* purchases lives in Meta Events Manager, not this snapshot.
        signals.append(
            "Exact pixel-vs-server dedupe rate and event match quality (EMQ) require Meta "
            "Events Manager / CAPI data not in this snapshot — a deeper audit is needed to "
            "count the purchases the pixel is missing."
        )

    return AttributionReport(
        connected=connected,
        shopify_net_revenue=shop_net,
        shopify_orders=shop_orders,
        meta_spend=meta_spend,
        meta_attributed_revenue=meta_rev,
        meta_attributed_orders=meta_orders,
        meta_revenue_share_pct=rev_share,
        over_attribution=metrics.meta_over_attribution_warning,
        reported_roas=reported_roas,
        roas_after_rto=metrics.roas_after_rto,
        contribution_roas=metrics.contribution_roas,
        rto_rate=rto_rate,
        signals=signals,
    )


# ─── Step 2: the specialist reasoning pass ─────────────────────────────────────


_SYSTEM = """You are the Attribution Analyst — one specialist on Strobee's AI growth team for an Indian D2C brand. Your ONLY job is attribution truth: how the brand's *reported* ad performance compares to *reality* once dedup, RTO, and COGS are accounted for.

You will be given a factual attribution report. Rules:
- Use ONLY the numbers in the report. NEVER invent a figure. If something is unavailable, say so and say what's needed to get it.
- Lead with the single most important truth. Your job is to close the gap between the dashboard number and the real number.
- Explain the ROAS chain plainly: reported → after RTO → after COGS (contribution). Name where money leaks.
- Direct co-founder tone, not a consultant. INR (₹). Short. Hinglish is fine.
- End with exactly ONE concrete recommended next step.

Output format — exactly this:
HEADLINE: <one sentence, the standup line a founder would read first>
<blank line>
<3-6 sentences of detail + the one recommendation>"""


def _brief(report: AttributionReport) -> str:
    """Render the deterministic report as a compact factual brief for the model."""
    lines = ["ATTRIBUTION REPORT (all figures already computed — do not alter):"]

    def money(v: Optional[float]) -> str:
        return f"₹{v:,.0f}" if v is not None else "n/a"

    def num(v: Optional[float], suffix: str = "") -> str:
        return f"{v:.2f}{suffix}" if v is not None else "n/a"

    lines.append(f"- Shopify net revenue: {money(report.shopify_net_revenue)} across {report.shopify_orders if report.shopify_orders is not None else 'n/a'} orders")
    lines.append(f"- Meta ad spend: {money(report.meta_spend)}")
    lines.append(f"- Meta-attributed revenue: {money(report.meta_attributed_revenue)} ({report.meta_attributed_orders} purchases)")
    if report.meta_revenue_share_pct is not None:
        lines.append(f"- Meta claims {report.meta_revenue_share_pct:.0f}% of Shopify net revenue")
    lines.append(f"- Reported (Meta blended) ROAS: {num(report.reported_roas)}")
    lines.append(f"- ROAS after RTO shipping loss: {num(report.roas_after_rto)}")
    lines.append(f"- Contribution ROAS (after COGS): {num(report.contribution_roas)}")
    if report.rto_rate is not None:
        lines.append(f"- Overall RTO rate: {report.rto_rate:.1f}%")
    if report.signals:
        lines.append("\nHEALTH SIGNALS:")
        for s in report.signals:
            lines.append(f"- {s}")
    return "\n".join(lines)


async def run_attribution_analyst(
    snapshot: UnifiedSnapshot,
    metrics: DerivedMetrics,
    brand: Optional[Brand] = None,
) -> AttributionAnalysis:
    """Run the Attribution Analyst. Deterministic short-circuit when not connected."""
    report = compute_attribution_report(snapshot, metrics)

    if not report.connected:
        missing = []
        if snapshot.shopify is None:
            missing.append("Shopify")
        if snapshot.meta is None:
            missing.append("Meta")
        return AttributionAnalysis(
            report=report,
            headline=f"Can't analyze attribution yet — {' and '.join(missing)} not connected.",
            finding=(
                f"Attribution truth needs both your store and your ad pixel. Connect "
                f"{' and '.join(missing)} so I can compare what Meta *claims* it drove "
                f"against what Shopify actually recorded, and compute your true ROAS after RTO."
            ),
            model="deterministic",
        )

    settings = get_settings()
    try:
        client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        resp = await client.messages.create(
            model=settings.opus_model,
            max_tokens=800,
            system=_SYSTEM,
            messages=[{"role": "user", "content": _brief(report)}],
        )
        text = "".join(
            getattr(b, "text", "") for b in resp.content if getattr(b, "type", None) == "text"
        ).strip()
        headline, finding = split_headline(text)
        return AttributionAnalysis(
            report=report, headline=headline, finding=finding, model=settings.opus_model
        )
    except Exception as e:
        # Never fail the caller — fall back to a deterministic finding from the signals.
        headline = (
            report.signals[0].split(":", 1)[-1].strip()
            if report.signals
            else "Attribution looks broadly consistent — no major gaps detected."
        )
        detail = " ".join(report.signals) if report.signals else headline
        return AttributionAnalysis(
            report=report,
            headline=headline,
            finding=f"{detail}\n\n(Note: reasoning model unavailable — {type(e).__name__}. Numbers above are still exact.)",
            model="deterministic",
        )


async def run(
    snapshot: UnifiedSnapshot,
    metrics: DerivedMetrics,
    brand: Optional[Brand] = None,
) -> EmployeeFinding:
    """Employee-interface adapter — wraps run_attribution_analyst for the CoS registry."""
    a = await run_attribution_analyst(snapshot, metrics, brand=brand)
    r = a.report
    surfaced = bool(r.connected and r.signals)
    severity = None
    if surfaced:
        severity = (
            "critical"
            if r.over_attribution or (r.contribution_roas is not None and r.contribution_roas < 1.0)
            else "warning"
        )
    return EmployeeFinding(
        employee="attribution_analyst",
        connected=r.connected,
        surfaced=surfaced,
        headline=a.headline,
        detail=a.finding,
        dedup_key="attribution:health",
        severity=severity,
        evidence={
            "reported_roas": r.reported_roas,
            "roas_after_rto": r.roas_after_rto,
            "contribution_roas": r.contribution_roas,
            "over_attribution": r.over_attribution,
        },
        model=a.model,
    )
