"""
Subscription plan definitions and limits.

Trial   — 14-day full access, then everything locks
Starter — ₹1,000/mo — weekly reports, no chat
Pro     — ₹3,000/mo — weekly reports + unlimited chat
"""

PLAN_LIMITS = {
    "trial":   {"daily_messages": -1, "model": "smart_routing", "chat_enabled": True,  "reports_enabled": True},
    "expired": {"daily_messages": 0,  "model": "haiku_only",    "chat_enabled": False, "reports_enabled": False},
    "starter": {"daily_messages": 0,  "model": "haiku_only",    "chat_enabled": False, "reports_enabled": True},
    "pro":     {"daily_messages": -1, "model": "smart_routing", "chat_enabled": True,  "reports_enabled": True},
}

TRIAL_DAYS = 14
