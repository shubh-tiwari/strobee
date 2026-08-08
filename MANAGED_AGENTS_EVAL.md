# Managed Agents (CMA) — Evaluation

**Question:** should the Strobee agent company run on Anthropic's Managed Agents platform
instead of the self-hosted Tool-Runner loop inside FastAPI?

**Answer: defer.** Keep self-hosting for now. The reasoning + the reference design + the
trigger to revisit are below. Companion to `AGENT_ARCHITECTURE.md` (rung 4).

---

## What CMA gives us, mapped to our primitives

| Our piece | CMA equivalent | Fit |
|---|---|---|
| CoS synthesizer + employee loop | Managed agent loop (Anthropic runs it) | ⚠️ we don't need a hosted loop — ours is cheap and debuggable |
| 6h asyncio heartbeat (`cron/insights`) | Scheduled deployment (cron) | ⚠️ a deployment fires **one session per schedule**, not per-brand |
| Approval-gated writes (`write_exec`) | `permission_policy: always_ask` + `tool_confirmation` | ✅ clean mapping |
| Per-brand spend cap | Per-agent token budget (`task_budget`) | ⚠️ token budget ≠ ₹ ad-spend cap; our cap still lives in the tool |
| Encrypted integration creds | Vaults (auto-refresh OAuth, env-var secrets at egress) | ✅ genuinely nice |
| `audit_log` | Session event stream + observability | ✅ overlaps |
| Employee roster | `multiagent: {type: coordinator, agents: [...]}` | ✅ maps well |
| MCP read tools (`service/mcp_server.py`) | MCP connector (agent `mcp_servers` + vault) | ✅ this is the reusable seam |
| Hosted sandbox (bash / files / code exec) | The core of CMA | ❌ **our employees are API-callers — they don't need a sandbox** |

## Reference design (if we adopted it later)

- **Agent:** one CoS *coordinator* agent rostering `attribution` / `media_buyer` / `logistics`
  / `market_scout` sub-agents (`multiagent`). Model per the routing table (opus/sonnet).
- **Tools:** the `service/mcp_server.py` read tools via the **MCP connector** (agent
  `mcp_servers` → our server URL; a **vault** holds the Strobee brand token + `ANTHROPIC_API_KEY`).
  Writes stay as custom tools gated by `always_ask` → founder `tool_confirmation`, still
  capped in `write_exec`.
- **Environment:** `cloud`, `networking: limited` (only our MCP host + the ad/logistics APIs).
  We would barely use the bash/file sandbox — a signal CMA is heavier than we need.
- **Heartbeat:** a **scheduled deployment** per cron `0 */6 * * *`. Caveat: one deployment
  fires one session, so either one deployment whose session loops brands, or one deployment
  per brand (1000/org cap). Our single asyncio loop over all brands is simpler and free.

## Why defer

1. **We're API-callers, not sandbox-needers.** CMA's core value is a hosted per-session
   container for bash/files/code. Our employees call Meta/Shopify/etc. and reason — no
   container needed. We'd pay platform complexity for a feature we don't use.
2. **Per-brand scheduling maps awkwardly.** Our 6h asyncio loop iterates every brand in one
   cheap process; CMA deployments are per-schedule, not per-tenant.
3. **Beta + lock-in vs. a working loop.** The self-hosted Tool-Runner path runs on infra we
   already operate (FastAPI/Postgres/Redis on Railway), is debuggable, and is cheap. Moving
   to a beta platform trades that for managed-ops we don't yet need.
4. **Zero merchants.** There's no scale or ops burden for CMA to relieve.

## Trigger to revisit

Adopt CMA when **any** of these becomes true:

- Managing the self-hosted loop (cron, retries, per-brand creds, isolation) becomes a real
  ops burden across many paying brands — and **vaulted per-brand credential auto-refresh**
  would remove meaningful toil.
- We need **per-session isolation** to run heavier/untrusted operations (bash, code exec,
  file generation) that our API-only tools don't currently require.
- We want Anthropic to **own the agent loop** so we stop maintaining it.

The `service/mcp_server.py` server is the low-cost seam: whenever we do adopt CMA, the
coordinator connects to it via the MCP connector — no rewrite of the read tools.
