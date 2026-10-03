# Media Buyer Agent v2 — Optimize & Act Plan

**From flagging one pause to running your paid accounts.** Today the Media Buyer spots a
bleeding campaign and proposes a single pause. Next: it hands you a daily optimization plan —
cut losers, scale winners, shift budget, kill wasted spend — and executes it with your approval.
Because it moves real money, **the guardrails *are* the product.**

> Companion to `AGENT_ARCHITECTURE.md` and `STORE_AGENT_PLAN.md`. Fits the existing model: the
> **`ads` MCP server gaining write tools** + the Media Buyer employee gaining more proposal types,
> all gated by `write_exec` (the same spend cap + `WRITES_ENABLED` switch).
> Interactive version: <https://claude.ai/code/artifact/3216c31f-37d6-4ba6-96b7-b447f63aedc7>

---

## 01 · The agentic tools — Meta + Google, approval-gated

Each is a real ad-platform write, **capped · approval-gated · reversible.** Grouped by risk tier.

| Tool | What it does | API · scope | Risk | Tier |
|---|---|---|---|---|
| **Pause the bleeder** | Pause a campaign / ad set / keyword below the ROAS floor | Meta pause · Google pause · ads write | med | 1 |
| **Cut budget** | Reduce (not kill) spend on a marginal campaign | budget update · ads write | med | 1 |
| **Shift budget** | Move ₹ from a loser to a proven winner, within the cap | budget update · ads write | med | 1 |
| **Add negatives** | Block wasteful search terms (Google) | negative keywords · Google write | low | 1 |
| **Pause OOS ads** | Stop ads pointing at out-of-stock SKUs (with Store/Marketplace) | ad status · ads write | med | 1 |
| **Scale a winner** | Raise budget on high-ROAS — step-limited, within cap | budget update · ads write | high | 2 |
| **Duplicate winner** | Clone a winning ad set to a fresh audience | create ad set · ads write | high | 2 |
| **Tune bid strategy** | Adjust tROAS / tCPA targets on a campaign | bidding · ads write | high | 2 |
| **Build audiences** | Custom / lookalike from Shopify customers (with Retention) | custom audiences · ads write | high | 3 |
| **Launch campaign** | Stand up a new campaign from a brief (with Brand Strategist creative) | create campaign · ads write | high | 3 |

**Honest limits:** creative generation, pixel/CAPI fixes, and cross-platform attribution stay with
the Attribution Analyst / Brand Strategist — the Media Buyer moves budget and structure, it doesn't
invent creative alone.

---

## 02 · The interaction — a daily optimization plan

Not forty scattered alerts — one plan, with projected impact, approved as a batch or move-by-move.

```
📈 Media Buyer · today's moves
   🔻 Pause "Diwali-Prospecting" — 0.8× ROAS, bleeding          +₹1.9k/day freed
   🔀 Shift ₹2k/day from Jeans-Broad → Kurtas-Retarget (3.4×)   ~+₹6.8k/day rev
   ⛔ Add 4 negative keywords on Search — wasted ₹4.1k last wk   +₹4.1k/wk saved
   [ Approve all ]   [ Review each ]
```

- **Projected impact per move** — freed spend, est. revenue — so you decide with numbers, not vibes.
- **Batch or per-move approval** — one tap to run the plan, or pick.
- **Reversible** — pause↔resume, budgets snapshotted; one-tap undo any move.
- **Surfaces in Pulse** — each proposed move is a 🔐 approval card in your feed.

---

## 03 · Governance — the guardrails ARE the product

This spends real money, so the safety model is stricter than any other employee.

- **💰 Daily spend cap** — the hard gate: the max ₹/day the agent may move. Reuses `write_exec`'s per-brand cap. Over it → downgraded to a manual task.
- **📏 Step limits** — no single move shifts more than X% (or ₹Y); no more than N moves/day. Prevents one big swing.
- **🔐 Approval-gated** — every write is drafted, queued, and only runs on your OK (or per-move in the plan).
- **↩︎ Reversible** — pause↔resume; budget/bid values snapshotted before every change; per-move + batch undo.
- **🚫 Protected list** — campaigns you mark "don't touch" are never proposed or altered.
- **⏳ Cooldowns** — no flip-flopping the same campaign within 24h; every action logged to `audit_log`.

**Auto-pilot (opt-in, later):** within the cap + step limits, act without per-move approval and send
a daily digest with undo. Off by default — trust is earned move by move first.

---

## 04 · Build ladder

1. **Plan-only — read-only, ship now.** Media Buyer produces the daily optimization plan with projected impact as proposals. No writes, no new scopes. Immediate value + demo.
2. **Do-it-manually (interim).** The plan tells you the exact moves + amounts to make in Ads Manager. Value before write access.
3. **Tier-1 write tools.** Pause, cut, shift budget, negatives, OOS-ad pause — capped + step-limited + reversible. Needs Meta `ads_management` + Google Ads write.
4. **Tier-2/3 scale & create.** Scale winners, duplicate, bid tuning, audiences, new campaigns — most guardrails; auto-pilot optional.

### The dependency — bigger than Store's
Steps 3–4 need **ad-account write access**: Meta `ads_management` (advanced access, App Review —
stricter than read) and a write-approved Google Ads developer token. Real money = real review.
Until then, **Step 1 (plan) and Step 2 (do-it-manually) deliver value with today's read-only
insights** — and the whole flow is already dry-runnable behind `WRITES_ENABLED=false`.
