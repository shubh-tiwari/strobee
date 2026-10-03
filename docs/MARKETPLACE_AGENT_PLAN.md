# Marketplace Agent v2 — The Ops Teammate Plan

**Stop reading you reports. Start doing the ops grunt-work.** Selling on Amazon + Flipkart means
hours a week of reconciliation, chasing reimbursements, fixing suppressed listings, and syncing
stock. The Marketplace agent's real unlock isn't more analysis — it's **taking that repetitive work
off the founder's (and their ops person's) plate.**

> Companion to `AGENT_ARCHITECTURE.md`, `STORE_AGENT_PLAN.md`, `MEDIA_BUYER_PLAN.md`, `AGENT_METRICS.md`.
> Fits the existing model: a **`marketplace` MCP server gaining write tools** + the Marketplace
> employee gaining reconciliation, claim-detection, and proposals, all gated by `write_exec`.
> Interactive version: <https://claude.ai/code/artifact/7dde7da7-5aa0-44ff-80c5-fe884f5e72b9>

---

## 01 · The redundant work it removes

Each row is a chore that eats a seller's week today. **This is the point of the agent.**

| Chore | What the founder / team does today | What the agent does |
|---|---|---|
| **Reimbursement claims** 💰 | Rarely audits — leaves money on the table for lost/damaged FBA units, wrong fees, wrong weight charges | Scans settlement data, **finds every owed rupee**, drafts & files the claim |
| **Settlement reconciliation** | Eyeballs settlement CSVs against orders in a spreadsheet | Auto-matches orders↔payouts, flags every fee discrepancy & short-payment |
| **Listing hygiene** | Finds suppressed / inactive / incomplete listings only when sales drop | Detects suppressed & incomplete listings, proposes the fix |
| **Stock sync & replenishment** | Manually tracks stranded inventory & stock-outs across channels | Flags stranded / OOS, proposes restock qty & FBA shipments |
| **Buy Box & repricing** | Manually checks who owns the Buy Box & competitor prices | Monitors Buy Box, proposes/auto-reprices within a set floor |
| **Returns reconciliation** | Trusts marketplace return charges; rarely disputes wrong ones | Matches returns, flags wrongly-charged & un-returned units |
| **Reviews & account health** | Reacts late to bad reviews, ODR/late-shipment dings, policy strikes | Surfaces negative & policy-violating reviews, watches health, drafts responses |
| **Deal & event enrollment** | Scrambles to enroll SKUs for Great Indian Festival / Big Billion Days | Prepares eligible-SKU enrollment & coupon setup for approval |
| **Report pulling** | Logs in, downloads CSVs, re-uploads them | Pulls reports on a schedule (once API access lands) |

---

## 02 · The agentic tools by risk tier

Amazon SP-API + Flipkart Seller API. **Approval-gated · reversible where the platform allows.**

| Tool | Does | API | Risk | Tier |
|---|---|---|---|---|
| **Claim finder + filer** | Detect owed reimbursements, draft & submit claims | SP-API `Finances` + FBA reimbursements | low | 1 |
| **Reconciler** | Match orders↔settlements, flag discrepancies (read-only) | SP-API `Reports` / CSV | low | 1 |
| **Listing fixer** | Restore suppressed, complete missing attributes | SP-API `Listings` · Flipkart Listings | med | 1 |
| **Stock manager** | Flag stranded/OOS, update stock, draft FBA replenishment | SP-API `FBA Inventory` | med | 2 |
| **Repricer** | Reprice to win Buy Box, never below floor | SP-API `Pricing` | high | 2 |
| **Sponsored-ads optimizer** | Bids, negatives, ACOS (with Media Buyer) | Amazon Ads API | high | 2 |
| **Listing creator + A+** | New listings, A+ / rich content | SP-API `Listings` / Catalog | high | 3 |
| **Deal / event enroller** | Enroll SKUs in festival events, coupons | SP-API deals · Flipkart | high | 3 |

**Careful with money-side accuracy:** over-claiming reimbursements or gaming metrics risks account
health — the claim finder proposes only defensible, evidence-backed claims and never auto-files
borderline ones.

---

## 03 · The interaction — a "found you money" digest

The reconciliation grind becomes one weekly review you approve in a tap.

```
🛒 Marketplace agent · this week
   💰 Found ₹43,200 in un-filed reimbursements — 18 lost FBA units, 6 fee overcharges   [file all]
   ⚠️ Settlement short by ₹8,900 vs orders — 4 payouts missing                          [dispute]
   🔧 3 listings suppressed (missing compliance attr) — losing ~₹2k/day                 [fix]
   📦 Hero SKU stranded in FBA — reattach & restock 120 units                           [approve]
   [ Approve all ]   [ Review each ]
```

Every item is an approval card in Pulse. Reversible actions apply on one tap; irreversible ones
(filing a claim, enrolling a deal) always confirm explicitly.

---

## 04 · Governance

- **🔐 Approval-gated** — reuses the task engine + `write_exec`: proposal → `waiting_approval` → apply.
- **↩︎ Reversible where possible** — price/stock/listing edits snapshot prior state. Claims & deal enrollment are **not** reversible → explicit confirm, never auto.
- **🛡️ Account-health-safe** — never proposes an action that risks ODR, policy strikes, or over-claiming. Defensible evidence required for every claim.
- **📋 Scoped & audited** — SP-API restricted-data roles requested minimally; every write logged to `audit_log`.

---

## 05 · Build ladder

1. **CSV reconciler + claim finder — ships now.** Founder uploads the Amazon/Flipkart settlement CSV (same upload flow q-commerce already uses); agent reconciles and lists every owed rupee to claim. **No API, real money found — the wedge.**
2. **Read API.** SP-API Reports/Finance replaces manual CSV upload with scheduled auto-pull. Needs SP-API app + read roles.
3. **Tier-1 write tools.** File claims, fix/restore listings, dispute returns — approval-gated. Needs SP-API restricted write roles.
4. **Tier-2/3.** Repricer, stock/replenishment, ads, listing creation, deal enrollment — most guardrails.

### The dependency
Steps 2–4 need **Amazon SP-API access** (an LWA-registered app; **restricted-data roles** for
Finance/PII need Amazon approval) and Flipkart Seller API credentials. But **Step 1 needs none of
it** — it runs on the settlement CSV the seller already exports, and "we found you ₹43k you were
owed" is the same hidden-money wedge as the attribution audit. **Build that first; earn the API
access later.**
