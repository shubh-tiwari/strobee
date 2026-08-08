# Strobee — MCP + Agent Protocol Architecture

**From single-shot chat to a governed agent company.**

The reasoning plane (employee agents) is separated from the action plane (MCP‑wrapped
integrations) by a task + governance layer, all on the Python / asyncio / Postgres /
Redis stack we already run.

> Companion doc to the product vision. The interactive version was drafted as an
> artifact: <https://claude.ai/code/artifact/6bad4b00-9c34-4ac4-810f-a24e7aab2ced>

---

## Status (2026-07-24)

- ✅ **Rung 1 shipped** (uncommitted on `main`): Attribution Analyst (`service/agents/`),
  model-string fix (`claude-sonnet-5` + `claude-opus-4-8`), prompt caching
  (`prompts.build_cached_system`), cron arg-swap fix.
- ✅ **Rung 2 shipped** (uncommitted on `main`): `tasks` + `audit_log` tables (Alembic
  `d4c1f7a9b2e0`), the task store (`agents/store.py`), the deterministic Chief-of-Staff
  synthesizer (`agents/chief_of_staff.py`) wired into the 6h insights loop for Pro/trial
  brands, and the task-board + standup endpoints (`GET/PATCH /api/agents/tasks`,
  `GET|POST /api/agents/standup[/run]`). **Requires `alembic upgrade head` on deploy.**
- ✅ **Rung 3 (mostly) shipped** (uncommitted on `main`): Media Buyer (`agents/media_buyer.py`)
  + Logistics (`agents/logistics_analyst.py`) read-only employees on `sonnet-5`; a uniform
  employee interface (`agents/base.py`); the **approval-gated write framework** —
  `agents/write_exec.py` (per-brand spend cap + `WRITES_ENABLED=False` dry-run master
  switch), proposals → `waiting_approval` tasks, and `POST /api/agents/tasks/{id}/approve|reject`.
  Plus **Market Scout** (`agents/market_scout.py`, web-search research w/ citations),
  a logged-in `GET /api/agents/market-scout`, and the **public email-gated lead magnet**
  `POST /api/scout/preview` (IP + global daily caps). No new migration.
  **Deferred:** flipping `WRITES_ENABLED` on (blocked on Meta/Google write scopes / app
  review); a structured Ad Library data partner (Scout uses web search until then).
- ✅ **Co-Pilot UI shipped** (uncommitted on `main`): new protected route
  `frontend/app/(protected)/copilot/page.tsx` — daily standup, task board with
  approve/reject, and on-demand Attribution Analyst + Market Scout panels. Plus
  `frontend/lib/agents.ts` (API client), `components/TaskItem.tsx`, and a Header nav link.
  Type-checks clean (`tsc --noEmit`); not run in a browser here.
- ⏭️ Everything further waits for a paying merchant — **still Phase 0** (zero
  merchants, unvalidated wedge). The bottleneck is a founder on a call, not this doc.

---

## 00 · Where we're starting from

The redesign builds on the live `service/` FastAPI app (~82 modules) — **not** the legacy
Node `backend.js` the older `.claude/CLAUDE.md` describes (`backend.js` / `frontend.js`
are prototype). Three facts set the baseline:

- **No tool-use / MCP / agent layer yet** — `chat/routes.py` is a single streamed
  `messages.stream()`; "intelligence" is the hand-built `recommendations.py` engine.
  The agent layer is genuinely new.
- **The plumbing already exists** — per-platform packages (`shopify/ meta/ google/
  logistics/ …`) each with `client.py`+`models.py`; `aggregator.fetch_unified_snapshot()`
  already fans out across platforms via `asyncio.gather`; three 6-hourly asyncio loops
  (`cron/sync · insights · reports`) are the heartbeat.
- **Two free wins** (done in rung 1) — `cache_control` on the large static prompt prefix;
  bump `anthropic>=0.86` + swap the retiring `claude-sonnet-4-20250514` → `claude-sonnet-5`
  / `claude-opus-4-8`.

---

## 01 · The layered architecture

**The rule:** the reasoning plane never touches an external API directly — it only calls
MCP tools, so every action is typed, gated, budgeted, and audited at one boundary.

```mermaid
flowchart TD
    F["🧑 Founder — CEO<br/>(Next.js): SSE chat · daily standup · task board"]
    O["🧭 Orchestration plane (Python · asyncio)<br/>Chief-of-Staff synthesizer · heartbeat scheduler (6h loops) · task engine · approval + audit"]
    R["🤖 Reasoning plane — employee agents (Tool Runner loops)<br/>Attribution · Media Buyer · Store/CRO · Logistics · Marketplace · Q-commerce · Brand Strategist · Market Scout"]
    M["🔌 Action / data plane — MCP servers (wrap existing integration pkgs)<br/>read tools + approval-gated write tools"]
    S["🗄️ State — Postgres (tasks · audit_log · snapshots · conversations) + Redis (cache)"]
    E["🌐 External — Shopify · Meta · Google · Shiprocket · Amazon/Flipkart · Blinkit/Zepto CSV · Meta Ad Library"]

    F <-->|standup + approvals| O
    O <-->|dispatch / structured findings| R
    R <-->|tool calls — the only way out| M
    M <--> S
    M --> E
```

---

## 02 · The MCP layer — tools grouped by employee domain

Each MCP server wraps integration code we already have; the server boundary **is** the
per-employee toolset. Start in-process (`@beta_tool` functions on the Tool Runner);
graduate a server to real MCP transport when it should be reusable across hosts
(Claude Code, Managed Agents, the Market Scout demo).

| MCP server | Wraps | Representative tools | Access |
|---|---|---|---|
| **attribution** _(crown jewel)_ | `shopify/ meta/` | `pixel_capi_health` · `dedupe_report` · `reconcile_shopify_meta` · `true_roas` | read |
| **ads** | `meta/ google/` | `get_insights` · `propose_budget_shift` · `pause_campaign` | read · write·gated |
| **commerce** | `shopify/` | `orders` · `oos_vs_advertised` · `update_pdp` · `set_price` | read · write·gated |
| **logistics** | `logistics/providers.py` | `rto_by_region` · `courier_scorecard` · `recommend_courier` | read |
| **marketplace** | `amazon/ flipkart/` | `buybox_status` · `generate_listing` · `sync_listing` | read · write·gated |
| **qcommerce** | `blinkit/ zepto/ parser.py` | `availability` · `ad_spend` (from `parsed_data`) | read |
| **market-scout** _(outward · new)_ | new module | `ad_library_search` (public) · `trend_scan` · `competitor_reviews` | read |

**Write tools never call the vendor API directly.** They validate against a per-brand
policy (e.g. ad-spend ≤ ₹X/day), then create an *approval-gated task* instead of
executing. The real vendor write runs only after the founder approves — the trust
boundary lives in the tool layer, not the model.

---

## 03 · Agent protocol — two modes, one task store

Coordination is deterministic where it must be reliable (the scheduled heartbeat) and
model-driven where it must be flexible (interactive questions). Both read/write the same
`tasks` table.

**Heartbeat — scheduled fan-out** (on the existing 6h asyncio loop; deterministic Python,
not model-driven delegation):
1. Fan out employees in parallel (`asyncio.gather`, as `aggregator` already does).
2. Each runs a Tool Runner loop over its MCP toolset → returns **structured findings** (forced schema).
3. CoS agent synthesizes findings → one standup + new tasks.
4. Auto-detect + advance task status; queue founder nudges.

**Interactive — Chief-of-Staff live** (streamed over the existing SSE endpoint):
- CoS agent (Tool Runner) reads the latest cached findings per employee.
- Pulls fresh data live via MCP tools when needed.
- Cross-employee synthesis = the `2.6 → 1.9 → 1.4` standup.
- Proposes actions as approval-gated tasks, never silent writes.

**Model routing** — extend the existing `pick_model()` to route by employee role × complexity:

| Tier | Model | Employees |
|---|---|---|
| Reasoning | `claude-opus-4-8` | Attribution · Brand Strategist · Chief-of-Staff synthesizer |
| Workhorse | `claude-sonnet-5` | Media Buyer · Store/CRO · Logistics · Marketplace · Q-commerce · Market Scout |
| Cheap/fast | `claude-haiku-4-5` | status classification · the existing common-question cache |

---

## 04 · Governance — the Paperclip primitives, mapped to real mechanisms

| Primitive | Mechanism |
|---|---|
| 💰 **Budgets** | Token: `output_config.task_budget` caps each agent loop. Ad-spend: app-level per-brand cap checked *inside the write tool* before any vendor call — the real guardrail. |
| 🔐 **Approvals** | Tool Runner per-turn hook: a write tool returns "queued", writes an approval-gated `task`, executes only after the founder approves. (Or Managed Agents `always_ask` + `tool_confirmation`.) |
| 📜 **Audit** | Every tool call → `audit_log` (agent, tool, input, result, ts). The "who moved my ROAS" answer and the debugging trace in one table. |

```sql
-- tasks — the shared state between employees and founder
tasks(id, brand_id, title, phase,
      owner        -- 'agent' | 'founder' | 'approval'
      created_by   -- which employee raised it
      status       -- todo|scheduled|blocked|waiting_approval|done|dismissed
      depends_on, payload jsonb, approved_at, evidence jsonb)
```

---

## 05 · Self-hosted Tool Runner vs Managed Agents — the call

Anthropic's **Managed Agents (CMA)** ships the Paperclip primitives as managed infra:
per-agent budgets, cron "scheduled deployments" (our heartbeat), approval policies, audit,
a multiagent coordinator, and vaulted credentials. Tempting — but most employees just call
APIs; they don't need the hosted *sandbox* (bash/files) that CMA is built around.

**Decision: self-host the Tool Runner inside FastAPI.** We already own the asyncio loops,
Postgres, Redis, and the integrations; the Tool Runner gives the agent loop + per-turn
approval hooks without a new platform, and keeps the loop debuggable and cheap. Revisit
**Managed Agents scheduled deployments** later *only if* we want managed cron + vaulted
creds + the coordinator without building them — not a pre-validation commitment.

---

## 06 · Build ladder

1. **Free wins + employee #1** ✅ *shipped 2026-07-24* — prompt-cache the static prefix,
   bump SDK + model strings, ship the **Attribution Analyst** as one Tool Runner agent
   over an in-process `attribution` toolset. Improves the current product immediately.
2. **Task engine + heartbeat** ✅ *shipped 2026-07-24* — `tasks` + `audit_log` tables, the
   task store, and the (deterministic v1) CoS synthesizer wired into the 6h insights loop
   to emit the daily standup for paying brands. Graduates to an LLM synthesizer once
   multiple employees produce findings that need arbitration.
3. **Add employees + gated writes** ✅ *shipped 2026-07-24* — Media Buyer + Logistics
   read-only employees; the approval-gated write framework (spend cap + audit) as a
   **dry-run** (`WRITES_ENABLED=False`) pending Meta/Google write scopes; and the Market
   Scout (web-search research) with its public email-gated lead magnet. Remaining: flip
   live writes on after app review, and a structured Ad Library data partner for the Scout.
4. **Graduate to MCP transport + evaluate Managed Agents** ✅ *shipped 2026-07-24* — a
   read-only stdio MCP server (`service/mcp_server.py`, exposes attribution / snapshot /
   tasks / market-scout to any MCP host; needs `poetry add mcp`), and a written CMA
   evaluation (`MANAGED_AGENTS_EVAL.md`) — recommendation: **defer** (we're API-callers,
   not sandbox-needers; revisit when per-brand vaulted creds/isolation become an ops burden).

> **The honest flag.** This is the v3 target. We're still at Phase 0 — zero merchants,
> unvalidated wedge. Rung 1 alone is worth shipping because it improves today's product and
> de-risks the pattern; everything above rung 1 waits for a paying merchant.
