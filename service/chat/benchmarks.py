"""
Category-aware and tier-aware thresholds for Strobee's alert engine.

Rationale: a 70% COD ratio is alarming for a premium skincare brand in metros
but normal for an FMCG brand in Tier-3 markets. Same number, opposite meanings.
Hardcoded thresholds generate false alerts. These tables let recommendations.py
apply the right threshold given the brand's declared category + market tier.

Brand profile (category, primary_market_tier) comes from service/db/models.py
Brand fields (added in Alembic revision f2f91509f16b) via the settings UI
(service/brand/routes.py).

When either field is NULL (user hasn't completed profile), fall back to the
"other" / "mixed" defaults — behaves like pre-3C hardcoded thresholds.
"""

from typing import Optional


# ─── Category-driven benchmarks ──────────────────────────────────────────────
# Keys: cac_range, roas_after_rto_floor, tacos_max, return_rate_warning,
#       repeat_rate_floor, typical_margin_pct.
#
# Sources: mix of published D2C benchmarks and operator-reported ranges from
# Indian D2C community. Approximate by design — intended to catch outliers,
# not micro-tune. When in doubt, prefer wider bands (fewer false alerts).

CATEGORY_BENCHMARKS: dict[str, dict] = {
    "skincare": {
        "cac_range": (300, 500),
        "roas_after_rto_floor": 2.5,
        "tacos_max": 15,
        "return_rate_warning": 10,
        "repeat_rate_floor": 20,
        "typical_margin_pct": 55,
    },
    "fashion": {
        "cac_range": (200, 400),
        "roas_after_rto_floor": 2.2,
        "tacos_max": 18,
        "return_rate_warning": 25,   # fashion's baseline is much higher
        "repeat_rate_floor": 12,
        "typical_margin_pct": 35,
    },
    "fmcg": {
        "cac_range": (100, 250),
        "roas_after_rto_floor": 3.0,
        "tacos_max": 12,
        "return_rate_warning": 8,
        "repeat_rate_floor": 25,
        "typical_margin_pct": 25,
    },
    "electronics": {
        "cac_range": (400, 700),
        "roas_after_rto_floor": 2.0,
        "tacos_max": 10,
        "return_rate_warning": 12,
        "repeat_rate_floor": 8,      # low repeat rate is normal (durables)
        "typical_margin_pct": 20,
    },
    "wellness": {
        "cac_range": (250, 450),
        "roas_after_rto_floor": 2.5,
        "tacos_max": 15,
        "return_rate_warning": 10,
        "repeat_rate_floor": 25,
        "typical_margin_pct": 50,
    },
    "supplements": {
        "cac_range": (300, 500),
        "roas_after_rto_floor": 2.5,
        "tacos_max": 15,
        "return_rate_warning": 8,
        "repeat_rate_floor": 30,     # subscriptions drive high repeat
        "typical_margin_pct": 55,
    },
    "home": {
        "cac_range": (300, 600),
        "roas_after_rto_floor": 2.2,
        "tacos_max": 15,
        "return_rate_warning": 15,
        "repeat_rate_floor": 10,
        "typical_margin_pct": 40,
    },
    "other": {
        "cac_range": (200, 500),
        "roas_after_rto_floor": 2.0,
        "tacos_max": 15,
        "return_rate_warning": 15,
        "repeat_rate_floor": 15,
        "typical_margin_pct": 35,
    },
}


# ─── Tier-driven benchmarks ──────────────────────────────────────────────────
# Keys: cod_pct_warning, rto_rate_warning, rto_rate_critical,
#       cod_rto_rate_critical, high_cod_city_pct.

TIER_BENCHMARKS: dict[str, dict] = {
    "metro": {
        "cod_pct_warning": 50,          # COD >50% in metros is genuinely high
        "rto_rate_warning": 12,
        "rto_rate_critical": 18,
        "cod_rto_rate_critical": 22,
        "high_cod_city_pct": 70,
    },
    "tier2": {
        "cod_pct_warning": 65,
        "rto_rate_warning": 15,
        "rto_rate_critical": 22,
        "cod_rto_rate_critical": 28,
        "high_cod_city_pct": 75,
    },
    "tier3": {
        "cod_pct_warning": 80,          # tier-3 COD baseline really is ~75-80%
        "rto_rate_warning": 20,
        "rto_rate_critical": 28,
        "cod_rto_rate_critical": 35,
        "high_cod_city_pct": 85,
    },
    "mixed": {
        "cod_pct_warning": 70,
        "rto_rate_warning": 15,
        "rto_rate_critical": 25,
        "cod_rto_rate_critical": 28,
        "high_cod_city_pct": 80,
    },
}


DEFAULT_CATEGORY_BENCHMARKS = CATEGORY_BENCHMARKS["other"]
DEFAULT_TIER_BENCHMARKS = TIER_BENCHMARKS["mixed"]


def get_category_benchmarks(category: Optional[str]) -> dict:
    """Return category benchmarks. Falls back to 'other' defaults when NULL/unknown."""
    if not category:
        return DEFAULT_CATEGORY_BENCHMARKS
    return CATEGORY_BENCHMARKS.get(category, DEFAULT_CATEGORY_BENCHMARKS)


def get_tier_benchmarks(tier: Optional[str]) -> dict:
    """Return tier benchmarks. Falls back to 'mixed' defaults when NULL/unknown."""
    if not tier:
        return DEFAULT_TIER_BENCHMARKS
    return TIER_BENCHMARKS.get(tier, DEFAULT_TIER_BENCHMARKS)
