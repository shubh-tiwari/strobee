"""
Market Scout — the outward-looking employee.

Every other employee reads the brand's OWN data. The Scout reads the world outside it:
what competitors in the category are running, notable launches/pricing, and trending
creative formats. It needs ZERO customer data — which is exactly why it doubles as a
cold, no-login lead magnet (see service/scout/routes.py).

Data source (be honest about this):
  - The Meta Ad Library *API* only returns political/issue ads, not commercial D2C ads;
    scraping the Ad Library web UI violates Meta's ToS. So the legitimate mechanism for
    "what are competitors advertising / what's trending" is Claude's web-search tool —
    live research with citations. A structured commercial Ad Library feed would need a
    data partner; that's the seam noted below.
  - Requires the web-search server tool to be enabled for the org. If it isn't (or the
    tool type is wrong for the model), the run degrades gracefully to `available=False`
    rather than raising.

Routes to the sonnet-5 workhorse tier.
"""

from typing import Optional

from anthropic import AsyncAnthropic
from pydantic import BaseModel

from service.config import get_settings

# Basic web-search tool variant — broadest model compatibility. Newer models also accept
# `web_search_20260209` (dynamic filtering); swap here if you standardise on it.
_WEB_SEARCH_TOOL = {"type": "web_search_20250305", "name": "web_search", "max_uses": 5}
_MAX_PAUSE_RESUMES = 3

_SYSTEM = """You are the Market Scout on an Indian D2C brand's AI growth team. You look OUTWARD — at competitors and the market, never at the brand's own dashboards. Use the web-search tool to find CURRENT information; never state competitor activity or trends from memory.

Deliver:
1. 3-5 concrete, current observations — competitor ad angles/creative formats, notable launches or pricing moves, trending content formats in this category. Cite sources.
2. Exactly 2 specific creative directions the brand could test next, grounded in what you found.

If you can't find current info on something, say so plainly — do not fabricate. Direct co-founder tone, INR (₹) where relevant, India-first. Keep it tight.

Output exactly:
HEADLINE: <one sentence — the single most useful thing you found>
<blank line>
<the observations + the 2 directions>"""


class MarketScoutReport(BaseModel):
    category: str
    brand_name: Optional[str] = None
    available: bool  # did live web research actually run?
    headline: str
    intel: str  # synthesized findings (markdown)
    sources: list[str] = []
    model: str = "web_search"


def _build_brief(category: str, brand_name: Optional[str], competitors: Optional[list[str]]) -> str:
    parts = [
        f"Research the current marketing landscape for Indian D2C brands in the '{category}' category."
    ]
    if brand_name:
        parts.append(f"Frame it for a brand called '{brand_name}'.")
    if competitors:
        parts.append("Pay special attention to these competitors: " + ", ".join(competitors) + ".")
    parts.append(
        "Search for: competitor ad angles and creative formats running now, recent launches or "
        "pricing moves, and viral/trending content formats in this category."
    )
    return " ".join(parts)


def _extract(resp) -> tuple[str, list[str]]:
    """Pull the assistant text + any cited/searched URLs out of a response."""
    text_parts, urls = [], []
    for block in resp.content:
        btype = getattr(block, "type", None)
        if btype == "text":
            text_parts.append(getattr(block, "text", ""))
        elif btype == "web_search_tool_result":
            content = getattr(block, "content", None) or []
            for r in content:
                u = getattr(r, "url", None)
                if u:
                    urls.append(u)
    # de-dupe URLs preserving order
    seen = set()
    deduped = [u for u in urls if not (u in seen or seen.add(u))]
    return "".join(text_parts).strip(), deduped


async def run_market_scout(
    category: str,
    brand_name: Optional[str] = None,
    competitors: Optional[list[str]] = None,
) -> MarketScoutReport:
    """Run outward market research via web search. Degrades gracefully if unavailable."""
    settings = get_settings()
    model = settings.sonnet_model
    brief = _build_brief(category or "d2c", brand_name, competitors)

    try:
        client = AsyncAnthropic(api_key=settings.anthropic_api_key)
        messages = [{"role": "user", "content": brief}]
        resp = None
        for _ in range(_MAX_PAUSE_RESUMES + 1):
            resp = await client.messages.create(
                model=model,
                max_tokens=1600,
                system=_SYSTEM,
                tools=[_WEB_SEARCH_TOOL],
                messages=messages,
            )
            if resp.stop_reason != "pause_turn":
                break
            messages.append({"role": "assistant", "content": resp.content})

        text, urls = _extract(resp)
        # Parse "HEADLINE: ..." first line.
        headline, intel = text, text
        lines = text.splitlines()
        for i, ln in enumerate(lines):
            if ln.strip():
                headline = ln.strip()
                intel = "\n".join(lines[i + 1:]).strip() or text
                break
        if headline.upper().startswith("HEADLINE:"):
            headline = headline.split(":", 1)[1].strip()

        if not text:
            raise RuntimeError("empty response")

        return MarketScoutReport(
            category=category,
            brand_name=brand_name,
            available=True,
            headline=headline or "Market scan complete.",
            intel=intel,
            sources=urls,
            model=model,
        )
    except Exception as e:
        return MarketScoutReport(
            category=category,
            brand_name=brand_name,
            available=False,
            headline="Market Scout is temporarily unavailable.",
            intel=(
                "Live competitor/trend research couldn't run right now "
                f"({type(e).__name__}). This feature needs Claude's web-search tool enabled "
                "for the workspace. Once enabled, the Scout returns current competitor ad "
                "angles, launches, and trending formats — with sources."
            ),
            model="unavailable",
        )
