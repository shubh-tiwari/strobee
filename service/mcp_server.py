"""
Strobee MCP server — graduates the agent company's READ capabilities to real MCP
transport so any MCP host (Claude Desktop/Code, or a future Managed Agent via the MCP
connector) can query a brand's Strobee data.

Scope + safety:
  - READ-ONLY. No task writes, no approvals, no external mutations — an MCP host gets
    the same grounded reads the employees use, nothing that spends money or changes state.
  - Single-brand: scoped to STROBEE_MCP_BRAND_ID (the operator points it at one brand).
    This keeps auth trivial for the local-host use case — the server has whatever DB
    access its own env grants, and exposes exactly one brand's data.
  - stdio transport (the standard local-host shape). For a remote/multi-tenant HTTP+SSE
    server with per-caller brand auth, this is the module to extend.

Run:
    poetry add mcp            # not yet a dependency — see pyproject note
    STROBEE_MCP_BRAND_ID=<uuid> poetry run python -m service.mcp_server

Claude Desktop config (claude_desktop_config.json):
    "strobee": {
      "command": "poetry",
      "args": ["run", "python", "-m", "service.mcp_server"],
      "env": {"STROBEE_MCP_BRAND_ID": "<uuid>", "DATABASE_URL": "...", "REDIS_URL": "...",
              "ANTHROPIC_API_KEY": "..."}
    }
"""

import os

from mcp.server.fastmcp import FastMCP

from service.database import SessionLocal
from service.db.crud import get_brand_by_id
from service.chat.aggregator import fetch_unified_snapshot
from service.chat.metrics import compute_derived_metrics
from service.agents.attribution import run_attribution_analyst
from service.agents.market_scout import run_market_scout
from service.agents.store import list_tasks

mcp = FastMCP("strobee")

_DEFAULT_DAYS = 30


def _brand_id() -> str:
    bid = os.environ.get("STROBEE_MCP_BRAND_ID", "").strip()
    if not bid:
        raise RuntimeError("STROBEE_MCP_BRAND_ID is not set — point this server at one brand.")
    return bid


@mcp.tool()
async def attribution_report() -> str:
    """Attribution truth: reported vs. true ROAS after dedup/RTO/COGS, over-attribution,
    and CAPI/dedup health signals for the connected brand."""
    brand_id = _brand_id()
    async with SessionLocal() as db:
        brand = await get_brand_by_id(db, brand_id)
        snapshot = await fetch_unified_snapshot(brand_id, _DEFAULT_DAYS, db)
        metrics = compute_derived_metrics(snapshot, brand=brand)
        a = await run_attribution_analyst(snapshot, metrics, brand=brand)
    return f"{a.headline}\n\n{a.finding}"


@mcp.tool()
async def snapshot_summary() -> str:
    """A compact cross-channel summary for the brand: ad spend, channel-distinct revenue,
    true ROAS after RTO, contribution ROAS, and RTO loss."""
    brand_id = _brand_id()
    async with SessionLocal() as db:
        brand = await get_brand_by_id(db, brand_id)
        snapshot = await fetch_unified_snapshot(brand_id, _DEFAULT_DAYS, db)
        m = compute_derived_metrics(snapshot, brand=brand)

    def fmt(v, money=True):
        if v is None:
            return "n/a"
        return f"₹{v:,.0f}" if money else f"{v:.2f}"

    lines = [
        f"Total ad spend: {fmt(m.total_ad_spend)}",
        f"Channel-distinct revenue: {fmt(m.total_revenue)} ({m.total_orders} orders)",
        f"ROAS after RTO: {fmt(m.roas_after_rto, money=False)}",
        f"Contribution ROAS: {fmt(m.contribution_roas, money=False)}",
        f"RTO loss: {fmt(m.rto_loss)}",
    ]
    if m.true_cac is not None:
        lines.append(f"True CAC (incl. logistics): {fmt(m.true_cac)}")
    return "\n".join(lines)


@mcp.tool()
async def open_tasks() -> str:
    """The brand's open task board — what the agent company has flagged for the founder."""
    brand_id = _brand_id()
    async with SessionLocal() as db:
        tasks = await list_tasks(db, brand_id, include_closed=False)
    if not tasks:
        return "No open tasks."
    out = []
    for t in tasks:
        sev = f"[{t.severity}] " if t.severity else ""
        owner = f" ({t.owner})" if t.owner != "founder" else ""
        out.append(f"- {sev}{t.title}{owner}")
    return "\n".join(out)


@mcp.tool()
async def market_scout(category: str = "", competitors: str = "") -> str:
    """Outward competitor/trend research (web search). Pass a category to override the
    brand's; `competitors` is an optional comma-separated list to focus on."""
    brand_id = _brand_id()
    async with SessionLocal() as db:
        brand = await get_brand_by_id(db, brand_id)
    cat = category.strip() or (brand.category if brand else None) or "d2c"
    comp = [c.strip() for c in competitors.split(",") if c.strip()] or None
    report = await run_market_scout(cat, brand_name=brand.name if brand else None, competitors=comp)
    parts = [report.headline, "", report.intel]
    if report.sources:
        parts += ["", "Sources:", *[f"- {u}" for u in report.sources[:5]]]
    return "\n".join(parts)


def main() -> None:
    mcp.run()  # stdio transport


if __name__ == "__main__":
    main()
