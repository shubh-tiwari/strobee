"""
Model routing — picks Haiku vs Sonnet based on query complexity and plan.
"""

from service.plans import PLAN_LIMITS

SIMPLE_PATTERNS = [
    "what is", "what's", "how much", "total", "show me", "list",
    "give me", "current", "today", "yesterday", "this week",
    "revenue", "spend", "orders", "roas", "cac", "aov",
    "status", "connected", "hi", "hello", "hey", "thanks",
]

COMPLEX_PATTERNS = [
    "why", "analyze", "compare", "strategy", "recommend",
    "should i", "what should", "deep dive", "breakdown",
    "optimize", "plan", "forecast", "trend", "correlation",
    "root cause", "debug", "investigate", "audit",
]


def pick_model(message: str, plan: str, settings) -> str:
    """Return the Claude model ID to use for this message."""
    limits = PLAN_LIMITS.get(plan, PLAN_LIMITS["expired"])
    model_strategy = limits["model"]

    if model_strategy == "haiku_only":
        return settings.haiku_model

    msg_lower = message.lower().strip()

    if model_strategy == "haiku_default":
        # Upgrade to Sonnet only for clearly complex queries
        for pattern in COMPLEX_PATTERNS:
            if pattern in msg_lower:
                return settings.sonnet_model
        return settings.haiku_model

    # smart_routing (growth/pro): default Sonnet, downgrade simple lookups to Haiku
    if len(msg_lower) < 40:
        for pattern in SIMPLE_PATTERNS:
            if pattern in msg_lower:
                return settings.haiku_model

    return settings.sonnet_model
