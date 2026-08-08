"""
Specialist agents — the "employee" layer of the Strobee agent company.

Each agent owns one analytical domain, reasons over the already-computed
UnifiedSnapshot / DerivedMetrics, and returns a structured finding that the
Chief-of-Staff synthesizer (future) or a direct endpoint can surface.

First employee: the Attribution Analyst (service.agents.attribution) — the
crown-jewel wedge: reported vs. true ROAS, over/under-attribution, CAPI/dedup
health, RTO impact. Read-only; it never writes to any external platform.
"""
