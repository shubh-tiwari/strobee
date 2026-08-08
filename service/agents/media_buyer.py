"""
Media Buyer — employee #2 (read + propose).

Owns the Meta + Google ad accounts: spots bleeding campaigns and CPM/ROAS drift, and
proposes ONE conservative pause when a campaign is clearly losing money. Proposals are
never executed here — they become approval-gated tasks (see chief_of_staff + write_exec).

Routes to the sonnet-5 workhorse tier (per the model-routing plan).
"""

from typing import Optional

from service.config import get_settings
from service.chat.models import UnifiedSnapshot, DerivedMetrics
from service.db.models import Brand
from service.agents.base import EmployeeFinding, ProposedAction, reason

# Ad platforms don't report per-campaign daily spend in the snapshot; approximate a
# daily figure from the lookback window so cap checks are in the right ballpark.
_LOOKBACK_DAYS = 30
# A campaign must be spending at least this much over the window before we'd propose
# touching it — avoids proposing pauses on noise.
_MIN_SPEND_TO_ACT = 1500.0

_SYSTEM = """You are the Media Buyer on an Indian D2C brand's AI growth team. Your job: judge Meta + Google ad efficiency and say what to do about the money. Use ONLY the numbers in the report; never invent one. Direct co-founder tone, INR (₹), short. If a pause is proposed, explain the one-line rationale. End with the single most important action.

Output exactly:
HEADLINE: <one sentence a founder reads first>
<blank line>
<2-5 sentences of detail>"""


def _worst_campaign(campaigns, roas_attr="roas", spend_attr="spend", name_attr="campaign_name"):
    """Return the lowest-ROAS campaign with meaningful spend, or None."""
    eligible = [c for c in campaigns if getattr(c, spend_attr, 0) >= _MIN_SPEND_TO_ACT]
    if not eligible:
        return None
    return min(eligible, key=lambda c: getattr(c, roas_attr, 0))


async def run(
    snapshot: UnifiedSnapshot,
    metrics: DerivedMetrics,
    brand: Optional[Brand] = None,
) -> EmployeeFinding:
    meta = snapshot.meta
    google = snapshot.google
    connected = meta is not None or google is not None

    if not connected:
        return EmployeeFinding(
            employee="media_buyer",
            connected=False,
            surfaced=False,
            headline="No ad accounts connected.",
            detail="Connect Meta or Google to let the Media Buyer watch spend efficiency.",
            dedup_key="media_buyer:not_connected",
        )

    lines = ["MEDIA BUYER REPORT (figures already computed — do not alter):"]
    proposals: list[ProposedAction] = []
    worst_severity = "info"
    surfaced = False

    if meta is not None:
        lines.append(f"- Meta: spend ₹{meta.spend:,.0f}, blended ROAS {meta.blended_roas:.2f}, {len(meta.campaigns)} campaigns")
        bleeding = [c for c in meta.campaigns if c.roas < 2.0 and c.spend >= _MIN_SPEND_TO_ACT]
        for c in sorted(bleeding, key=lambda x: x.roas)[:5]:
            lines.append(f"  • {c.campaign_name}: ROAS {c.roas:.2f}, spend ₹{c.spend:,.0f}, CPM ₹{c.cpm:.0f}")
        if bleeding:
            surfaced = True
            worst_severity = "warning"
        worst = _worst_campaign(meta.campaigns)
        if worst is not None and worst.roas < 1.0:
            worst_severity = "critical"
            daily = worst.spend / _LOOKBACK_DAYS
            proposals.append(
                ProposedAction(
                    kind="meta_pause_campaign",
                    summary=f"Pause Meta campaign '{worst.campaign_name}' (ROAS {worst.roas:.2f}, losing money)",
                    params={"platform": "meta", "campaign_name": worst.campaign_name},
                    est_daily_delta=round(daily, 2),
                )
            )

    if google is not None:
        lines.append(f"- Google: spend ₹{google.total_spend:,.0f}, blended ROAS {google.blended_roas:.2f}, {len(google.campaigns)} campaigns")
        g_bleeding = [c for c in google.campaigns if c.roas < 2.0 and c.spend >= _MIN_SPEND_TO_ACT]
        for c in sorted(g_bleeding, key=lambda x: x.roas)[:5]:
            lines.append(f"  • {c.campaign_name} [{c.status}]: ROAS {c.roas:.2f}, spend ₹{c.spend:,.0f}")
        if g_bleeding:
            surfaced = True
            if worst_severity == "info":
                worst_severity = "warning"

    if proposals:
        lines.append(f"\nPROPOSED ACTION (needs founder approval): {proposals[0].summary}")

    brief = "\n".join(lines)
    model = get_settings().sonnet_model
    headline, detail = await reason(model, _SYSTEM, brief) if surfaced else ("", "")
    if not headline:
        # deterministic fallback
        if surfaced:
            headline = "Bleeding ad spend detected — some campaigns are below the ROAS floor."
            detail = brief
            model = "deterministic"
        else:
            headline = "Ad spend looks efficient — no campaigns below the ROAS floor."
            detail = headline
            model = "deterministic"

    return EmployeeFinding(
        employee="media_buyer",
        connected=True,
        surfaced=surfaced,
        headline=headline,
        detail=detail,
        dedup_key="media_buyer:efficiency",
        severity=worst_severity if surfaced else None,
        evidence={
            "meta_blended_roas": meta.blended_roas if meta else None,
            "google_blended_roas": google.blended_roas if google else None,
        },
        proposals=proposals,
        model=model,
    )
