# Agent Action Metrics — What We Track (agent-wide)

**One measurement layer for every agentic action** — the Store agent's fixes, the Media Buyer's
moves, and every employee that follows. If agents are going to propose and execute changes, we
need to know: are they *used*, are they *trusted*, and do they actually *move the number*.

> Companion to `AGENT_ARCHITECTURE.md`, `STORE_AGENT_PLAN.md`, `MEDIA_BUYER_PLAN.md`.
> This is the measurement half of the roadmap's **Phase 2 (tracked suggestion cards)** and
> **Phase 3 (impact timeline)** — see `CLAUDE.md`. Read the Goodhart section before optimizing anything.

---

## The core unit: the action funnel

Every proposal an employee makes is one **action** with a lifecycle. Track each stage, per action,
per employee. All of it is derivable from the existing `tasks` status transitions + `audit_log`
(no new subsystem — see Instrumentation below).

```
proposed → seen → decided ─┬─ approved → applied ─┬─ kept
                           ├─ dismissed           └─ reverted (undo)
                           └─ deferred ("later")
```

| Stage | Definition | Signals |
|---|---|---|
| **Proposed** | Agent surfaced the action | volume, per-employee mix |
| **Seen** | Founder opened / viewed the card | reach — are proposals even noticed? |
| **Decided** | Approved / dismissed / deferred | engagement |
| **Applied** | Write executed successfully | did it actually run? |
| **Reverted** | Founder used undo after apply | regret / quality (low = good) |
| **Kept** | Applied and not reverted after N days | durable value |

---

## Tier 1 — Adoption & trust (the health check)

| Metric | Formula | Why it matters | Watch for |
|---|---|---|---|
| **Approval rate** | approved / proposed | Are proposals relevant? | Too high → agent only proposes trivia (Goodhart) |
| **Dismiss rate** | dismissed / proposed | Noise level | Rising → agent is spamming |
| **Defer rate** | deferred / proposed | "Good idea, not now" backlog | Big backlog → prioritization is off |
| **Revert rate** | reverted / applied | **Trust signal** — bad writes | Any spike = stop and inspect |
| **Time-to-decision** | decided_at − proposed_at | Are decisions easy? | Long → proposal isn't clear/convincing |
| **Active employees / brand** | employees with ≥1 approved action | Is the *team* used, or one agent? | Only 1 active → rest are dead weight |

---

## Tier 2 — Value & outcome (the anti-vanity layer)

Counts lie. Weight by money, and measure realized impact — not proposal volume.

| Metric | Definition | Notes |
|---|---|---|
| **Value-weighted acceptance** | Σ(est. ₹ impact of approved) / Σ(est. ₹ impact of proposed) | The counter to raw approval rate — did the *high-value* ones land? |
| **Proposed vs realized ₹** | est. impact at proposal vs measured impact after | Calibration — is the agent's ₹ estimate honest? |
| **Spend moved** (Media Buyer) | ₹/day paused, cut, shifted, scaled | Direct action volume in money terms |
| **₹ saved** | wasted spend removed (pauses, negatives, OOS-ad kills) | The Media Buyer's clearest win |
| **Conversion lift** (Store) | before/after on the fixed surface | Only on isolable levers — see below |
| **True-ROAS delta** | attribution-adjusted ROAS before vs after a batch | Ties actions back to the crown-jewel metric |

**Per-suggestion before/after — isolable levers only.** Do NOT publish an aggregate "Strobee ROI"
number (roadmap Phase 3 constraint). Only attribute impact where one lever changed and the outcome
is cleanly measurable (a paused campaign's freed spend; a PDP's conversion after a copy rewrite).
Everything else is reported as "applied," not "caused."

---

## Tier 3 — Safety & governance (does the cap work?)

| Metric | Definition | Why |
|---|---|---|
| **Cap-blocked actions** | actions downgraded to manual by the spend cap | Proves the guardrail fires |
| **Reverts within 24h** | regret rate | Sharpest quality signal — a fast undo means a bad call |
| **Step-limit hits** | proposals trimmed to stay under per-move limits | Are agents trying to swing too big? |
| **Protected-list saves** | proposals suppressed by "don't touch" | Guardrail coverage |
| **Auto-pilot ratio** (when enabled) | auto-applied / total applied | How much trust is delegated — watch reverts alongside |
| **Time-to-apply** | approved_at − applied_at | Execution latency / failures |

---

## The Goodhart guard — read this before optimizing

An LLM optimizing for "acceptance" will **drift toward easy-to-accept, low-value suggestions**
(rename this, add that alt text) and away from the hard, valuable calls (kill this ₹50k/mo campaign).
Raw approval rate is a trap.

**The rule:** never optimize approval count. Optimize **value-weighted acceptance**, and hold it
against three counter-metrics that expose gaming:

- **Revert rate** — cheap accepts that get undone aren't value.
- **Realized vs proposed ₹** — inflated estimates get caught here.
- **High-value acceptance specifically** — track the approval rate of the top-quartile-₹ proposals
  as its own line. If that falls while total approval rises, the agent is gaming the metric.

---

## Instrumentation — where the data already lives

Almost all of this is derivable from what we already have — no new logging subsystem:

- **`tasks`** — status transitions (`todo → waiting_approval → approved/rejected → done`), `created_by`
  (owning employee), `dedup_key`, timestamps. The funnel is a query over status + timestamps.
- **`audit_log`** — every executed write, actor, and before/after snapshot (already the undo source).
  Reverts, applied volume, and ₹ moved come from here.

**Small additions to make the value tier work:**
- `tasks.est_impact_inr` — the agent's ₹ estimate at proposal time (enables proposed-vs-realized).
- `tasks.applied_at` / `tasks.reverted_at` — explicit apply/undo timestamps (some inferable from `audit_log`).
- `audit_log.impact_measured_inr` — backfilled after N days for isolable levers (Phase 3).

**Build order:** the funnel + Tier-1 adoption metrics need only the existing tables — buildable
alongside Phase 2 suggestion cards. Tier-2 value metrics need the `est_impact_inr` field and the
Phase-3 before/after backfill, so they land later. Don't ship a value dashboard before the
before/after measurement exists — a made-up ROI number is worse than none.
