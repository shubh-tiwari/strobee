# Agent Expansion Survey — room to grow the rest of the team

The three detailed plans (`STORE_AGENT_PLAN.md`, `MEDIA_BUYER_PLAN.md`, `MARKETPLACE_AGENT_PLAN.md`)
each take one employee from *"analyzes and reports"* → *"removes a chore and takes an
approval-gated action."* This doc surveys the **remaining** employees for the same jump — so we
know where the room is before writing full plans.

> Companion to `AGENT_ARCHITECTURE.md` and the three agent plans. Metrics for every action per
> `AGENT_METRICS.md`. Same governance pattern throughout: proposal → `waiting_approval` → apply,
> gated by `write_exec`.

---

## The remaining employees, ranked by how fast they expand

| Agent | Redundant work it could remove | Agentic actions (approval-gated) | Ships-now wedge | Real dependency |
|---|---|---|---|---|
| **Brand Strategist** ⭐ | Writing ad copy, PDP copy, campaign briefs, festival calendars | Generate copy variants, creative briefs, festival campaign plans — *feeds* Store/Media Buyer/Retention | **Now** — pure content, no external write | Just the LLM key (the empty `ANTHROPIC_API_KEY`) |
| **Attribution** ⭐ | Manually checking pixel/CAPI health & dedupe | Diagnose → then **actually close the gap** (deploy server-side CAPI events, fix dedupe) | Diagnosis ships now (it's the audit) | Meta CAPI + GTM/Shopify write — **the Pro monetizing action** |
| **Logistics** | Chasing NDRs, picking courier per order, eating weight overcharges | NDR follow-up, courier-allocation rules, **weight-discrepancy dispute filing**, hold/convert risky COD | **Now** — weight-dispute finder = "found money" from Shiprocket data | Shiprocket write / disputes + a comms channel |
| **Retention** | Building win-back / abandoned-cart / replenishment flows, segmenting, blasting | Launch flows, build churn/LTV segments → push to ad audiences, draft + schedule campaigns | Now — churn cohorts + drafted win-back msg (you send) | **WhatsApp / email API** (Wati / Interakt / Klaviyo) |
| **Market Scout** | Manually researching competitors, ads, trends | Deeper: Meta Ad Library, competitor price/review tracking → feed ideas to Brand Strategist / Media Buyer | Now (web search) | Optional data sources (Ad Library, OpenSEO) |
| **Q-commerce** | Pulling reports from 3 portals, tracking SOV, q-comm ad waste | CSV reconcile → ad-waste + OOS-ad finder; *later* portal scraping | Now — CSV ad-waste finder | **No public API** — writes need fragile headless scraping (defer) |
| **Chief of Staff** | You triaging every proposal | Orchestrate: sequence approvals, batch the daily plan, learn to auto-approve trusted low-risk categories | Now — it already synthesizes | It's the **auto-pilot governor** for all the above |

---

## Four things to pull out

**1. Two agents expand immediately with zero external permissions — Brand Strategist and Attribution.**
Brand Strategist is pure generation (copy, briefs, calendars) that feeds every other agent — needs
*nothing* but the LLM. Attribution's "close the gap" action **is literally the roadmap's monetizing
move** (the tripwire audit → Pro "monitor & close it" for ₹3k). Both are blocked today only by the
**empty `ANTHROPIC_API_KEY`** — fix that and they light up.

**2. One shared dependency unlocks two agents at once: a comms channel.**
Retention (win-back, abandoned cart) *and* Logistics (NDR address-confirmation to cut RTO) both need
**WhatsApp Business / email**. Wiring one ESP is a platform capability that pays off twice — treat
it as its own build, not per-agent.

**3. The "found money" pattern repeats — that's the point.**
Store finds conversion leaks, Marketplace finds reimbursements, and **Logistics finds
weight-discrepancy overcharges** (Shiprocket routinely over-bills on weight; almost no one disputes
it). Same hidden-money wedge as attribution, on data already pulled. Logistics is the strongest of
the un-planned three for that reason.

**4. Q-commerce is the honest laggard.** No public API means real automation needs headless scraping
(fragile; the roadmap already flags it as future). It stays mostly analytical for now — don't
over-invest.

---

## Caveats (said plainly)

- **Phase 0 discipline:** zero merchants as of 2026-07-24. This is a menu to sequence *after* the
  attribution wedge is validated, not a build queue for tomorrow.
- **Nothing LLM-driven runs until the API key is set** — every "generate" / "reason" action falls
  back to deterministic stubs while `ANTHROPIC_API_KEY` is empty.

## Suggested write order (if/when we pick up)
1. **Logistics** — the third "found money" agent (weight disputes + NDR/RTO).
2. **Brand Strategist** — ships now, feeds Store / Media Buyer / Retention.
3. **Retention** — high value, gated on the comms-channel build.
4. **Comms channel** — platform capability unlocking Retention + Logistics NDR.
5. **Chief of Staff orchestration / auto-pilot** — after several employees produce trusted actions.
