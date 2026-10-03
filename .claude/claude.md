# CLAUDE.md — Strobedash

This file tells Claude everything it needs to know to work on this project.
Drop this in the root of your repo. Claude will read it at the start of every session.

---

## What This Product Is

**Strobedash** is the umbrella platform. **Strobee** is the first product
inside it — an **AI-native growth advisor for Indian D2C brands** — think of
it as a co-founder who has read every metric across Shopify, Meta Ads, Google
Ads, Shiprocket, Blinkit, and Zepto, and answers questions in plain English
(or Hinglish) like a sharp operator, not a dashboard.

The core insight: every existing tool shows data in silos. This product
**reasons across all channels simultaneously** — e.g. "your Meta ROAS looks
fine at 2.6, but after Xpressbees RTO losses your true ROAS is 1.4."

Target users: Indian D2C brand founders spending ₹10k–₹5L/month on ads,
stuck below ₹100cr revenue, who cannot afford a full-time CMO or analyst.

---

## Database Schema (PostgreSQL)

### `brands`

| column     | type        | notes              |
| ---------- | ----------- | ------------------ |
| id         | UUID PK     | gen_random_uuid()  |
| name       | TEXT        | brand display name |
| email      | TEXT UNIQUE | login email        |
| created_at | TIMESTAMPTZ |                    |

### `integrations`

| column        | type        | notes                                                |
| ------------- | ----------- | ---------------------------------------------------- |
| id            | UUID PK     |                                                      |
| brand_id      | UUID FK     | → brands.id                                          |
| platform      | TEXT        | shopify \| meta \| google \| shiprocket \| clickpost |
| access_token  | TEXT        | encrypted at rest                                    |
| refresh_token | TEXT        | Google only                                          |
| shop_domain   | TEXT        | Shopify only (e.g. mybrand.myshopify.com)            |
| account_id    | TEXT        | Meta/Google ad account ID                            |
| token_expiry  | TIMESTAMPTZ |                                                      |
| meta          | JSONB       | platform-specific extra data                         |
| connected_at  | TIMESTAMPTZ |                                                      |

### `snapshots`

| column     | type        | notes                               |
| ---------- | ----------- | ----------------------------------- |
| id         | UUID PK     |                                     |
| brand_id   | UUID FK     |                                     |
| platform   | TEXT        | which channel this snapshot is from |
| data       | JSONB       | normalised metrics object           |
| fetched_at | TIMESTAMPTZ |                                     |

### `csv_uploads`

| column      | type        | notes                         |
| ----------- | ----------- | ----------------------------- |
| id          | UUID PK     |                               |
| brand_id    | UUID FK     |                               |
| platform    | TEXT        | blinkit \| zepto \| instamart |
| filename    | TEXT        | original filename             |
| parsed_data | JSONB       | normalised after parsing      |
| uploaded_at | TIMESTAMPTZ |                               |

### `conversations`

| column     | type        | notes                                       |
| ---------- | ----------- | ------------------------------------------- |
| id         | UUID PK     |                                             |
| brand_id   | UUID FK     |                                             |
| messages   | JSONB       | array of {role, content} — last 20 messages |
| updated_at | TIMESTAMPTZ |                                             |

---

## Integration Map

### Shopify

- **Auth**: OAuth 2.0 — `/auth/shopify` → `/auth/shopify/callback`
- **Scopes**: `read_orders,read_products,read_customers,read_analytics`
- **Key endpoints**:
  - `GET /admin/api/2024-01/orders.json` — revenue, returns, COD/prepaid
  - `GET /admin/api/2024-01/products.json` — SKU list
- **Webhook**: `POST /webhooks/shopify/orders` — invalidates cache on new order
- **Token**: Permanent (never expires)

### Meta Ads

- **Auth**: OAuth 2.0 — exchange short-lived → 60-day long-lived token
- **Key endpoints**:
  - `GET /{account_id}/insights` — account-level ROAS, spend, CTR
  - `GET /{campaign_id}/insights` — per-campaign breakdown
- **Fields needed**: `spend,purchase_roas,cpc,cpm,ctr,actions,action_values`
- **Token expiry**: 60 days — needs re-auth

### Google Ads

- **Auth**: OAuth 2.0 with refresh token (offline access)
- **Query language**: GAQL (Google Ads Query Language — like SQL)
- **Key queries**:
  - Campaign performance: `SELECT campaign.name, metrics.cost_micros, metrics.conversions_value FROM campaign`
  - Keyword performance: `SELECT ad_group_criterion.keyword.text, metrics.conversions FROM keyword_view`
- **Token expiry**: 1 hour — auto-refreshed using refresh_token
- **Extra header needed**: `developer-token` (get from Google Ads API Center)

### Shiprocket

- **Auth**: Email + password → JWT (valid 10 days)
- **Endpoint**: `POST https://apiv2.shiprocket.in/v1/external/auth/login`
- **Key endpoints**:
  - `GET /shipments` — all shipments with status, courier, city
- **Status codes**: DELIVERED, RTO, IN_TRANSIT, CANCELLED
- **Token expiry**: 10 days — re-auth needed

### ClickPost (enterprise alternative to Shiprocket)

- **Auth**: API key + username (no OAuth)
- **Endpoint**: `GET https://api.clickpost.in/api/v2/order-list/`
- **No expiry** — static API key

### Blinkit / Zepto / Instamart

- **No public API** — CSV upload only
- Brands export from:
  - Blinkit: `brands.blinkit.com` → Reports → Download CSV
  - Zepto: Zepto Ads Dashboard → Export
  - Instamart: Swiggy Ads Console → Download Report
- Column names differ per platform — normalised via `QCOMMERCE_COLUMN_MAP` in `qcommerce.js`
- Future: headless browser scraping of brand portals when CSV becomes painful

---

## AI / LLM Architecture

### Model

- `claude-sonnet-4-20250514` for all chat
- Streaming via SSE (`/api/:brandId/chat`)

### How grounding works

The system prompt is **dynamically built** from the brand's latest snapshots
every single request. No static examples. No hardcoded numbers. If a channel
isn't connected, the prompt says "NOT CONNECTED" for that section.

```
buildSystemPrompt(shopify, meta, google, logistics, qcommerce)
→ returns a prompt string with real numbers injected
→ passed as `system` in every Anthropic API call
```

### Conversation memory

- Last 20 messages stored in `conversations` table per brand
- Loaded and appended to every API call so context carries across sessions
- Older messages dropped (sliding window) to stay within context limits

### India-specific context baked into every prompt

- CAC benchmarks by category (skincare, fashion, FMCG, etc.)
- Festival calendar (Diwali, Holi, Mother's Day, IPL windows)
- COD RTO norms (25%+ = critical)
- Q-commerce conversion rate benchmarks (10–15% is strong)
- Tier 2/3 vs metro delivery pattern differences
- Courier performance benchmarks (BlueDart vs Xpressbees etc.)

---

## Caching Strategy (Redis)

| Cache key                     | TTL    | Invalidated by        |
| ----------------------------- | ------ | --------------------- |
| `shopify:{brandId}:{days}`    | 1 hour | Shopify order webhook |
| `meta:{brandId}:{days}`       | 1 hour | Background cron       |
| `google:{brandId}:{days}`     | 1 hour | Background cron       |
| `shiprocket:{brandId}:{days}` | 1 hour | Background cron       |
| `clickpost:{brandId}:{days}`  | 1 hour | Background cron       |

Background cron runs every 6 hours, deletes all cache keys for all brands,
forcing fresh fetches on next request.

---

## Environment Variables

```env
# App
APP_URL=https://yourdomain.com
PORT=3000

# Database
DATABASE_URL=postgresql://user:pass@localhost:5432/growthcofounder

# Redis
REDIS_URL=redis://localhost:6379

# Anthropic
ANTHROPIC_API_KEY=sk-ant-...

# Shopify
SHOPIFY_CLIENT_ID=
SHOPIFY_CLIENT_SECRET=

# Meta
META_APP_ID=
META_APP_SECRET=

# Google
GOOGLE_CLIENT_ID=
GOOGLE_CLIENT_SECRET=
GOOGLE_DEVELOPER_TOKEN=

# Logistics (stored per brand, not global)
# Shiprocket: brand provides email+password via UI
# ClickPost: brand provides API key via UI
```

---

## Key Business Rules Claude Must Know

1. **Never hallucinate numbers** — if a channel isn't in the snapshot, say so
2. **Always cite the source** — "According to your Shiprocket data..."
3. **Cross-channel reasoning is the product** — always try to connect insights
   across channels rather than answering in silos
4. **India-first defaults** — assume INR, Indian cities, Indian festivals
5. **Tone**: direct co-founder, not formal consultant. Short answers unless
   deep dive is requested. Hinglish is fine.
6. **Flag problems proactively** — if the data shows something wrong (OOS
   product being advertised, high RTO courier, ROAS below 2.0), say it upfront

---

## Current Status

- Deployed to production (as of 2026-04-13) following docs/DEPLOYMENT.md
- Stack: Railway (backend + Postgres), Vercel (frontend), Upstash Redis (Mumbai)
- Treat backend.js / frontend.js / schema / env changes as prod-affecting

---

## Roadmap — Tripwire + Suggestion Loop (planned 2026-04-13)

The onboarding ask (connect Shopify + Meta + Google + Shiprocket + CSVs up front)
is too heavy. Plan: land users via a narrow **Shopify + Meta tracking audit**
tripwire, then upsell into Strobee Pro once trust is built. In parallel,
structure Pro's chat as tracked suggestion cards so we can measure engagement
(and eventually outcomes).

**Delete each phase from this file once it ships — keep only active + next.**

**Constraints**: solo builder, no existing merchant access as of 2026-04-13.
Implication: serialise hard (one phase at a time), and Phase 0 is blocked on
merchant sourcing — which is the actual first job.

### 🟢 Active — Phase 0: Source merchants and validate the wedge

Goal: confirm the Shopify-vs-Meta Purchase attribution gap is meaningful in
real stores, before writing a line of audit code.

**Step A — get 3 merchants on a call** (this is the hard part, not the math):
- Indian D2C founder reach: Twitter/X DMs (active community), LinkedIn,
  D2C Secrets / IAMAI / local D2C Slack/WhatsApp groups, Shopify app community,
  warm intros from any investor/founder you know.
- Cold-DM hook: "Free 20-min Meta attribution audit — I'll compute how many
  Shopify purchases your Meta pixel is missing. No pitch, just the number."
- Realistic conversion: ~30–50 DMs → 3 calls booked.

**Step B — run the audit manually for each**:
- Shopify orders (30d) vs Meta `purchase` events (30d).
- Pull EMQ + dedupe health from Meta Events Manager / Ads API.
- Compute gap % and rough ₹ under-attribution.

**Step C — on each call, ask**:
1. Did you know this gap existed?
2. Would you pay ₹3k/mo for a tool that monitored and closed it?

**Exit criterion**: ≥2 of 3 show **>15% gap** AND say they'd pay.
If not met → stop, re-plan. Do not push through.

### 🔜 Next — Phase 1: Ship the audit

Only if Phase 0 passes. Free, email-gated tripwire. **Diagnose only** — Pro
does the fixing. Scope + non-goals to be detailed when Phase 0 exits.

### 🔜 Parallel — Phase 2: Suggestion cards in Pro chat

Structure freeform chat into tracked cards (done / dismiss / later). Low-risk
retention lever, independent of Phase 1. Watch for Goodhart — LLM will drift
toward easy-to-accept suggestions; track high-value acceptance as counter.

### 🔜 Deferred — Phase 3: Impact timeline

Not designed yet. Revisit after Phase 2 has ≥50 accepted suggestions across
≥10 brands. No aggregate "Strobee ROI" number — per-suggestion before/after
on isolable levers only.

### Pricing posture (revised)

- **Tracking audit**: free + email gate. Volume > ₹499.
- **Starter (₹1k)**: under review — may be cut if it muddies the funnel.
- **Pro (₹3k/mo)**: the only real monetising tier.
