"""
Subscription plan definitions and limits.

Trial   — 14-day full Pro access, then everything locks
Pro     — ₹3,000/mo — weekly reports + unlimited chat + brand-tuned alerts

Note: the "starter" plan was deprecated on 2026-04-13 as part of the Option A
pricing simplification. Existing rows are migrated to "pro" by migration
<next_alembic_rev>. Any stale request with plan='starter' is treated as 'pro'
via a fallback in the lookups below — safer than crashing during rollout.
"""

PLAN_LIMITS = {
    "trial":   {"daily_messages": -1, "model": "smart_routing", "chat_enabled": True,  "reports_enabled": True},
    "expired": {"daily_messages": 0,  "model": "haiku_only",    "chat_enabled": False, "reports_enabled": False},
    "pro":     {"daily_messages": -1, "model": "smart_routing", "chat_enabled": True,  "reports_enabled": True},
}

# Legacy plan → canonical plan. Any reads that hit this map should treat the
# looked-up plan as authoritative. Kept as a grace layer during rollout; can be
# removed once the migration has run on prod and confirmed.
LEGACY_PLAN_ALIASES = {
    "starter": "pro",
}


def resolve_plan(plan_str: str | None) -> str:
    """Normalise legacy plan values to the current set. Unknown → 'expired'."""
    if not plan_str:
        return "expired"
    if plan_str in LEGACY_PLAN_ALIASES:
        return LEGACY_PLAN_ALIASES[plan_str]
    if plan_str in PLAN_LIMITS:
        return plan_str
    return "expired"


TRIAL_DAYS = 14
