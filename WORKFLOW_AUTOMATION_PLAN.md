# Workflow Automation Plan — playbooks the founder builds

**From a team that advises → a team that runs your playbooks.** Today the employees surface
findings and propose actions one at a time. Workflow automation lets the founder say *"here's a
playbook, run it for me"* — turning the team into an autonomous ops crew that executes the founder's
rules, within the founder's guardrails.

> Companion to `AGENT_ARCHITECTURE.md`, the agent plans, `AGENT_METRICS.md`, and
> `MANAGED_AGENTS_EVAL.md`. Same governance spine throughout: every write step still routes through
> the approval task engine + `write_exec` (spend cap) + `audit_log`.

**The differentiator vs Zapier/Make:** they automate *dumb* steps (move data between apps). Strobee
automates *intelligent* steps — **every step is an AI employee reasoning over cross-channel data.**
"Zapier moves data; Strobee runs your growth playbooks with a team that thinks."

---

## 01 · Anatomy of a workflow

```
TRIGGER  →  CONDITION  →  STEPS (employees act)  →  APPROVAL GATE  →  OUTPUT
```

- **Trigger** — schedule ("every Monday 9am"), event ("RTO spikes", "new settlement CSV", "ROAS < 1.5", "OOS detected"), manual "run now", or "another workflow finished".
- **Condition** — when to proceed (`spend > ₹2k AND roas < 1.0`, `category = skincare`).
- **Steps** — employees do work: *analyze* (Attribution report) → *reason* (LLM) → *propose/execute* (write, gated) → *notify* (Pulse/WhatsApp) → *hand off* to another employee.
- **Approval gate** — founder review, or auto if the workflow is set to a trusted autonomy level.
- **Output** — a Pulse card, a message, or an applied change — all logged to `audit_log`.

---

## 02 · How a founder creates one — three ways, easiest first

1. **Templates (ships first).** A gallery of pre-built playbooks the founder toggles + sets thresholds on: *RTO Firefighter, Weekly Reimbursement Sweep, OOS Ad-Guard, ROAS Floor Enforcer, Festival Prep, Monday Digest.* No builder needed — reuses everything already built.
2. **Natural language (the AI-native part).** Founder types the playbook; an LLM compiles it into the structured workflow and shows it back to confirm:
   > *"Every Monday, check Meta campaigns; pause anything below 1× ROAS that's spent over ₹2k, and WhatsApp me the summary."*
   → trigger + condition + Media Buyer action + notify step → founder approves → live.
3. **Visual editor + custom API/tool steps (later, heaviest).**

---

## 03 · The powerful bit: cross-agent workflows

A single automation chaining multiple employees — what no dashboard can do:

> **OOS Guard:** Store detects a stock-out → Media Buyer pauses that SKU's ads → Marketplace hides
> the listing → Logistics flags in-transit units → founder gets one WhatsApp. One trigger, four
> employees, zero founder toil.

---

## 04 · Governance — guardrails inherited, not bypassed

The critical design rule: **a workflow cannot escape the existing guards.**

- Every write step still routes through `write_exec` (spend cap) + the approval task engine + `audit_log`.
- Per-workflow autonomy level, founder's choice: **notify-only / propose-and-approve / auto-within-limits.**
- **Dry-run / test mode** before a workflow goes live.
- **Pause / kill switch** per workflow.

---

## 05 · Fit with the stack — and the CMA line

The primitives already exist: task engine (`tasks` + dedup), employees, `write_exec`, `audit_log`,
the 6h cron heartbeat, Chief of Staff. The workflow engine is a thin layer on top:
- a `workflows` table (trigger + definition JSONB + autonomy level + enabled),
- a `workflow_runs` history table,
- a dispatcher (the existing cron + the Shopify order webhook evaluate triggers),
- an executor that just calls the existing employee functions. **No rewrite.**

**The `MANAGED_AGENTS_EVAL.md` connection:** as long as workflows are **config** (trigger +
condition + employee actions), the eval's "we're API-callers, no sandbox needed → self-host"
conclusion holds. The moment we allow **founder-authored custom code/tools** in a workflow, that is
*exactly* the doc's "per-session isolation for untrusted operations" trigger to revisit CMA. So:
self-host templates + NL + config workflows; if founders ever run arbitrary code, that's when the
CMA sandbox earns its place.

---

## 06 · Habit & retention design (the ethical half of the Hook)

Behavioral-design framing (Hook Model: Trigger → Action → Variable Reward → Investment). Borrow the
**structure and the honest levers**; reject the dopamine tricks — this is a financial-advice tool,
and trust is the only moat.

**The mapping — workflows fill the strongest slot:**

| Hook stage | In Strobee |
|---|---|
| **Trigger** (external + internal) | The morning WhatsApp/Pulse digest is the external cue; founder's "am I bleeding money?" anxiety is the internal one. **Workflow triggers ARE habit triggers** — build them as cues, not just cron. |
| **Action** | One tap to approve the day's moves — keep it that simple. |
| **Variable reward → variable *value*** | Each morning surfaces something different but reliably valuable (a reimbursement, an RTO spike). "What did my team find overnight?" is the honest slot-machine pull. |
| **Investment** | **Building a workflow is the Investment phase — the single strongest retention lever.** A founder who built 5 trusted playbooks has endowment + huge switching cost. Surface "your OOS-Guard saved ₹2k this week" so the investment visibly pays back. |

Supporting principles worth using (all truthful): **loss aversion** (already the wedge — "you're
owed ₹43k"), **goal-gradient / Zeigarnik** (a "tracking gap 72% closed" completion bar), **peak-end**
(lead every digest with the money-found peak, end on one clear action).

**Deliberately reject** — off-brand and trust-eroding for a money tool:
- ❌ Manufactured urgency / fake scarcity
- ❌ Variable rewards with no real value (dopamine for its own sake)
- ❌ Notification spam / engagement-for-engagement's-sake
- ❌ Guilt-trip streaks ("don't break your streak!") — a store-health *trend* is fine; the nag is not

**The two guardrails we already wrote down keep us honest:** `CLAUDE.md`'s tone rule ("direct
co-founder, not a manipulative consultant") and `AGENT_METRICS.md`'s Goodhart guard (optimize
*value-weighted* acceptance, never raw engagement). **Engagement is a byproduct of finding real
money — never the goal.**

---

## 07 · Build ladder

1. **Template gallery** — toggle + thresholds on pre-built cross-agent playbooks. Ships on today's stack; the cheap first slice that proves the pattern.
2. **NL → workflow compiler** — plain-English playbooks (needs the LLM key set).
3. **Event triggers** — real-time via Shopify webhooks + threshold watchers (beyond scheduled).
4. **Visual editor + custom tool steps** — heaviest; CMA-sandbox territory if code execution enters.

**Phase-0 caveat:** zero merchants as of 2026-08-07 — this is a large capability. The template
gallery is the cheap first slice; don't build the NL compiler before the templates prove founders
want playbooks at all.
