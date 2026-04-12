# SKILLS.md — Tech Stack & Developer Reference

Complete reference for every technology used in this project.
Keep this updated as new integrations are added.

---

## Core Stack

| Layer       | Technology       | Version                  | Why                                  |
| ----------- | ---------------- | ------------------------ | ------------------------------------ |
| Runtime     | Node.js          | 20+ (ESM)                | Async-first, great API ecosystem     |
| Framework   | Express.js       | 4.x                      | Lightweight, easy to extend          |
| Database    | PostgreSQL       | 15+                      | JSONB for flexible snapshot storage  |
| Cache       | Redis            | 7+                       | API response caching, session store  |
| Frontend    | Next.js          | 14+                      | React SSR, API routes, easy deploy   |
| Styling     | Tailwind CSS     | 3.x                      | Utility-first, fast to build         |
| AI          | Anthropic Claude | claude-sonnet-4-20250514 | Best reasoning for multi-source data |
| Job Queue   | BullMQ           | 4.x                      | Background sync, retry logic         |
| Scheduler   | node-cron        | 3.x                      | 6-hour sync trigger                  |
| File upload | Multer           | 1.x                      | CSV uploads from Q-commerce          |
| CSV parsing | csv-parser       | 3.x                      | Stream-based, handles large files    |

---

## NPM Dependencies

```json
{
  "dependencies": {
    "express": "^4.18.0",
    "axios": "^1.6.0",
    "pg": "^8.11.0",
    "redis": "^4.6.0",
    "@anthropic-ai/sdk": "^0.24.0",
    "multer": "^1.4.5",
    "csv-parser": "^3.0.0",
    "node-cron": "^3.0.3",
    "bullmq": "^4.15.0",
    "dotenv": "^16.3.0"
  },
  "type": "module"
}
```

---

## API Integrations Reference

---

### 1. Shopify Admin API

**Docs**: https://shopify.dev/docs/api/admin-rest

**Auth flow**:

```
Brand enters shop name (e.g. "mybrand")
→ GET /auth/shopify?shop=mybrand.myshopify.com&brand_id=xxx
→ Redirect to Shopify OAuth consent screen
→ Shopify redirects to /auth/shopify/callback?code=xxx
→ POST to https://{shop}/admin/oauth/access_token
→ Store permanent access_token
```

**Headers for every request**:

```js
{ "X-Shopify-Access-Token": access_token }
```

**Endpoints used**:

```
GET /admin/api/2024-01/orders.json
  ?status=any
  &created_at_min={ISO date}
  &limit=250

GET /admin/api/2024-01/products.json
  ?limit=250
```

**Order fields we use**:

- `total_price` — revenue
- `fulfillment_status` — "fulfilled" = delivered
- `financial_status` — "refunded" = returned
- `payment_gateway` — "cash_on_delivery" = COD
- `line_items[].title` — SKU name
- `line_items[].price` — SKU price
- `shipping_address.city` — city breakdown

**Webhook setup** (for real-time order sync):

```
POST https://{shop}/admin/api/2024-01/webhooks.json
{
  "webhook": {
    "topic": "orders/create",
    "address": "https://yourapp.com/webhooks/shopify/orders",
    "format": "json"
  }
}
```

Verify with HMAC: `X-Shopify-Hmac-Sha256` header

---

### 2. Meta Graph API (Ads)

**Docs**: https://developers.facebook.com/docs/marketing-apis

**Auth flow**:

```
GET /auth/meta?brand_id=xxx
→ Redirect to Facebook OAuth dialog
→ Facebook redirects to /auth/meta/callback?code=xxx
→ Exchange code for short-lived token (1hr)
→ Exchange short-lived → long-lived token (60 days)
→ Store long-lived token
```

**Token exchange** (short → long):

```
GET https://graph.facebook.com/v18.0/oauth/access_token
  ?grant_type=fb_exchange_token
  &client_id={META_APP_ID}
  &client_secret={META_APP_SECRET}
  &fb_exchange_token={short_lived_token}
```

**Account-level insights**:

```
GET https://graph.facebook.com/v18.0/{account_id}/insights
  ?access_token={token}
  &time_range={"since":"2024-01-01","until":"2024-01-31"}
  &fields=spend,purchase_roas,cpc,cpm,ctr,actions,action_values
  &level=account
```

**Campaign-level insights**:

```
GET https://graph.facebook.com/v18.0/{campaign_id}/insights
  ?access_token={token}
  &time_range=...
  &fields=spend,purchase_roas,impressions,clicks,ctr,actions,action_values
```

**Key fields to extract**:

- `spend` — total spend in INR
- `purchase_roas[0].value` — blended ROAS
- `actions` — array; find `action_type: "purchase"` for conversion count
- `action_values` — array; find `action_type: "purchase"` for revenue
- CAC = spend / purchase_count

**Scopes required**:
`ads_read,ads_management,business_management,read_insights`

---

### 3. Google Ads API

**Docs**: https://developers.google.com/google-ads/api/docs/start

**Auth flow**:

```
GET /auth/google?brand_id=xxx
→ Redirect to Google consent (access_type=offline, prompt=consent)
→ Google redirects to /auth/google/callback?code=xxx
→ POST to https://oauth2.googleapis.com/token
→ Get access_token (1hr) + refresh_token (permanent)
→ Store both; auto-refresh access_token when expired
```

**Auto-refresh**:

```js
POST https://oauth2.googleapis.com/token
{
  client_id, client_secret,
  refresh_token,
  grant_type: "refresh_token"
}
```

**Query language**: GAQL (SQL-like)

```
POST https://googleads.googleapis.com/v14/customers/{customer_id}/googleAds:searchStream
{
  "query": "SELECT campaign.name, metrics.cost_micros FROM campaign WHERE ..."
}
```

**Headers required**:

```js
{
  "Authorization": `Bearer ${access_token}`,
  "developer-token": process.env.GOOGLE_DEVELOPER_TOKEN
}
```

**Key GAQL queries**:

Campaign performance:

```sql
SELECT
  campaign.id, campaign.name, campaign.status,
  campaign.advertising_channel_type,
  metrics.cost_micros, metrics.conversions,
  metrics.conversions_value, metrics.impressions,
  metrics.clicks, metrics.ctr, metrics.average_cpc
FROM campaign
WHERE segments.date BETWEEN '20240101' AND '20240131'
  AND campaign.status = 'ENABLED'
```

Keyword performance:

```sql
SELECT
  ad_group_criterion.keyword.text,
  metrics.clicks, metrics.conversions,
  metrics.cost_micros, metrics.average_cpc
FROM keyword_view
WHERE segments.date BETWEEN '20240101' AND '20240131'
ORDER BY metrics.conversions DESC
LIMIT 20
```

**Cost conversion**: `cost_micros / 1,000,000 = INR amount`

---

### 4. Shiprocket API

**Docs**: https://apiv2.shiprocket.in/v1/external

**Auth**: Email + Password → JWT (10-day expiry)

```
POST https://apiv2.shiprocket.in/v1/external/auth/login
{ "email": "...", "password": "..." }
→ Returns { token: "eyJ..." }
```

**Headers for every request**:

```js
{ "Authorization": `Bearer ${token}` }
```

**Shipments list**:

```
GET https://apiv2.shiprocket.in/v1/external/shipments
  ?from=2024-01-01
  &to=2024-01-31
  &per_page=500
```

**Key shipment fields**:

- `status` — DELIVERED | RTO | IN_TRANSIT | OUT_FOR_DELIVERY | CANCELLED
- `payment_method` — COD | Prepaid
- `courier_name` — e.g. "Delhivery", "BlueDart", "Xpressbees"
- `customer_city` — city name
- `freight_charges` — shipping cost for that shipment

**RTO analysis logic**:

```js
const rtoRate = rtoShipments.length / totalShipments;
const codRTO = rtoShipments.filter((s) => s.payment_method === "COD");
// COD RTO > 25% = critical problem
```

---

### 5. ClickPost API

**Docs**: https://docs.clickpost.in

**Auth**: Static API key (no expiry)

**Shipments**:

```
GET https://api.clickpost.in/api/v2/order-list/
  ?username={username}
  &key={api_key}
  &start_date=2024-01-01
  &status=all
```

**Status codes**:

- `6` = DELIVERED
- `9` = RTO
- `3` = IN_TRANSIT

---

### 6. Q-Commerce CSV Format Reference

Since Blinkit/Zepto/Instamart have no public APIs, we parse their
CSV exports. Column names differ — handled by `QCOMMERCE_COLUMN_MAP`.

**Blinkit CSV export path**:
`brands.blinkit.com → Campaigns → Reports → Download`

**Zepto CSV export path**:
`Zepto Ads Dashboard → Analytics → Export CSV`

**Instamart CSV export path**:
`Swiggy Ads Console → Reports → Download`

**Normalised output shape** (regardless of source):

```js
{
  platform: "blinkit",
  totalSpend: 28400,
  totalRevenue: 94800,
  totalOrders: 1842,
  blendedROAS: "3.34",
  campaigns: [
    { name, spend, revenue, orders, impressions, clicks, roas }
  ],
  skuPerformance: [
    { name, orders, revenue, stockStatus }
  ]
}
```

**Stock status strings to watch for**:

- Blinkit: "Available", "Low Inventory", "Out of Stock"
- Zepto: "In Stock", "Limited Stock", "Unavailable"

---

## LLM Integration

**SDK**: `@anthropic-ai/sdk`

**Model**: `claude-sonnet-4-20250514`

**Streaming chat**:

```js
const stream = anthropic.messages.stream({
  model: "claude-sonnet-4-20250514",
  max_tokens: 1000,
  system: systemPrompt, // dynamically built from brand data
  messages: conversationHistory,
});

stream.on("text", (text) => {
  res.write(`data: ${JSON.stringify({ text })}\n\n`);
});
stream.on("end", () => res.end());
```

**System prompt structure**:

```
[Brand context]
[Shopify data snapshot]
[Meta Ads data snapshot]
[Google Ads data snapshot]
[Logistics data snapshot]
[Q-commerce data snapshot]
[India-specific benchmarks]
[Response style instructions]
```

**Context window management**:

- Keep last 20 messages in conversation history
- Snapshots are summarised (not raw JSON) to save tokens
- Each snapshot is ~200–400 tokens — 5 channels = ~1500 tokens context

---

## Infrastructure

### PostgreSQL Setup

```sql
-- Enable UUID generation
CREATE EXTENSION IF NOT EXISTS "pgcrypto";

-- All tables use UUID primary keys
-- JSONB used for flexible snapshot storage
-- ON CONFLICT DO UPDATE pattern for upserts
```

### Redis Patterns

```js
// Cache with TTL
await redis.setEx(key, 3600, JSON.stringify(data));

// Fetch with fallback
const cached = await redis.get(key);
if (cached) return JSON.parse(cached);

// Invalidate on webhook
await redis.del(`shopify:${brandId}:30`);
```

### BullMQ Background Jobs

```js
import { Queue, Worker } from "bullmq";

const syncQueue = new Queue("channel-sync", { connection: redis });

// Add job
await syncQueue.add(
  "sync-brand",
  { brandId },
  {
    repeat: { cron: "0 */6 * * *" },
  },
);

// Worker
new Worker(
  "channel-sync",
  async (job) => {
    await syncAllChannels(job.data.brandId);
  },
  { connection: redis },
);
```

---

## India-Specific Knowledge Base

These benchmarks are baked into every AI system prompt:

### CAC Benchmarks by Category

| Category          | Healthy CAC | Warning   | Critical |
| ----------------- | ----------- | --------- | -------- |
| Skincare / BPC    | ₹80–₹140    | ₹140–₹200 | >₹200    |
| Fashion / Apparel | ₹120–₹200   | ₹200–₹300 | >₹300    |
| FMCG / Food       | ₹40–₹90     | ₹90–₹150  | >₹150    |
| Health / Wellness | ₹150–₹250   | ₹250–₹400 | >₹400    |
| Electronics       | ₹200–₹400   | ₹400–₹600 | >₹600    |

### ROAS Benchmarks

| Channel         | Healthy | Warning | Pause |
| --------------- | ------- | ------- | ----- |
| Meta (skincare) | >2.5    | 1.8–2.5 | <1.8  |
| Google Search   | >3.0    | 2.0–3.0 | <2.0  |
| Google Shopping | >2.5    | 1.8–2.5 | <1.8  |
| YouTube / PMax  | >1.5    | 1.0–1.5 | <1.0  |
| Blinkit / Zepto | >3.0    | 2.0–3.0 | <2.0  |

### RTO Benchmarks

| Segment         | Normal | Warning | Critical |
| --------------- | ------ | ------- | -------- |
| Overall         | <12%   | 12–18%  | >18%     |
| COD             | <25%   | 25–35%  | >35%     |
| Prepaid         | <3%    | 3–6%    | >6%      |
| Tier 2/3 cities | <20%   | 20–30%  | >30%     |

### Festival Calendar (India)

| Festival         | Typical Dates | Category Impact          |
| ---------------- | ------------- | ------------------------ |
| Diwali           | Oct–Nov       | All categories — peak    |
| Holi             | Mar           | BPC, fashion, food       |
| Navratri         | Sep–Oct       | Fashion, jewellery       |
| Dussehra         | Oct           | Electronics, fashion     |
| Valentine's Day  | Feb 14        | Gifting, BPC             |
| Mother's Day     | 2nd Sun May   | Skincare, gifting        |
| Akshaya Tritiya  | Apr–May       | Gold, jewellery, gifting |
| Independence Day | Aug 15        | Fashion, appliances      |
| Republic Day     | Jan 26        | Electronics, fashion     |
| IPL Season       | Mar–May       | FMCG, snacks, beverages  |
| Wedding Season   | Nov–Feb       | Fashion, jewellery, BPC  |

### Q-Commerce Conversion Benchmarks

- Blinkit / Zepto click-to-order: **10–15%** (strong)
- Amazon: ~10%
- Flipkart: 5–10%
- D2C website: 1–3%

### Courier Performance (typical)

| Courier      | Metro RTO | Tier2/3 RTO | Best for                   |
| ------------ | --------- | ----------- | -------------------------- |
| BlueDart     | 3–5%      | 10–14%      | High-value, time-sensitive |
| Delhivery    | 5–8%      | 14–18%      | Scale, pan-India           |
| Ecom Express | 6–9%      | 15–20%      | Tier 2/3 reach             |
| Xpressbees   | 8–12%     | 20–28%      | Avoid for COD              |
| DTDC         | 7–11%     | 18–25%      | Budget option              |

---

## Current Integrations Status

| Service    | Auth Type        | API Stability    | Notes                              |
| ---------- | ---------------- | ---------------- | ---------------------------------- |
| Shopify    | OAuth 2.0        | ✅ Stable        | Permanent token, webhook available |
| Meta Ads   | OAuth 2.0        | ✅ Stable        | 60-day token, needs re-auth        |
| Google Ads | OAuth 2.0        | ✅ Stable        | Auto-refresh via refresh_token     |
| Shiprocket | JWT (email/pass) | ⚠️ 10-day expiry | Re-auth needed every 10 days       |
| ClickPost  | API Key          | ✅ Stable        | Static key, no expiry              |
| Blinkit    | CSV Upload       | ⚠️ Manual        | No API — brand uploads weekly      |
| Zepto      | CSV Upload       | ⚠️ Manual        | No API — brand uploads weekly      |
| Instamart  | CSV Upload       | ⚠️ Manual        | No API — brand uploads weekly      |

---

## Planned Integrations (Phase 2+)

| Service           | Auth Type    | Priority | Notes                                      |
| ----------------- | ------------ | -------- | ------------------------------------------ |
| Razorpay          | API Key      | High     | COD vs prepaid split, payment success rate |
| Delhivery         | API Key      | High     | Direct courier data (bypass Shiprocket)    |
| WhatsApp Business | Bearer Token | High     | Alert delivery to founders                 |
| Unicommerce       | OAuth        | Medium   | Inventory + warehouse management           |
| ONDC              | OAuth        | Medium   | First-mover analytics layer                |
| Flipkart Ads      | API Key      | Medium   | Marketplace ad spend                       |
| Amazon Ads        | OAuth        | Medium   | Amazon campaign data                       |
| Zoho Books        | OAuth        | Low      | True P&L integration                       |
