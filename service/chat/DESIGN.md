# Chat Agent Backend — Implementation Plan

## Context
The backend services for all platforms (Meta, Google, Amazon, Flipkart, Zepto, Blinkit, Logistics) are built. Now we need the chat agent that ties everything together — aggregating data from all channels, computing cross-channel metrics, generating smart alerts, and streaming AI responses grounded in real brand data.

## File Structure

```
service/chat/
  __init__.py
  models.py            # Request/response + UnifiedSnapshot + DerivedMetrics + Alert
  aggregator.py        # Parallel fetch from all 7 platform clients
  metrics.py           # Cross-channel derived metric computations
  recommendations.py   # Smart alert engine (13+ alert types)
  prompts.py           # Dynamic system prompt builder + India context
  routes.py            # SSE streaming chat + conversation CRUD
```

## Core Features

### 1. Dynamic System Prompt (prompts.py)
Injects real data into Claude's system prompt every request:
- Per-platform sections (META / GOOGLE / AMAZON / FLIPKART / ZEPTO / BLINKIT / LOGISTICS)
- "NOT CONNECTED" for missing platforms
- Cross-channel summary at top (true ROAS, TACoS, true CAC)
- Active alerts section
- India-specific benchmarks (CAC ranges, ROAS thresholds, festival calendar, COD norms, tier city classification)

### 2. Cross-Channel Derived Metrics (metrics.py)
| Metric | Formula |
|--------|---------|
| True ROAS | (total revenue - RTO loss) / total ad spend |
| True CAC | (total ad spend + total shipping cost) / total orders |
| Blended TACoS | total ad spend across all platforms / total revenue × 100 |
| RTO Loss | rto_count × avg_shipping_cost × 2 (forward + return) |
| COD Profitability Impact | extra cost of COD vs prepaid RTO differential |
| Provider Efficiency Score | weighted: delivery_rate(0.4) + (100-rto_rate)(0.3) + speed(0.2) + cost(0.1) |
| City-level Profitability | revenue per city vs RTO rate per city |

### 3. Smart Recommendations Engine (recommendations.py)
13 alert types across 6 categories:

**Campaign alerts:**
- Fatigue detection (declining CTR + rising CPM vs account average)
- Budget reallocation (ROAS >3 underspending, ROAS <1.5 overspending)
- Low quality score keywords (Google, QS < 5)

**RTO/Logistics alerts:**
- Overall RTO >20% critical
- COD RTO >25% critical
- Top RTO pincode warnings (>40% RTO, suggest COD disable)
- Underperforming courier (provider score <60)

**Inventory alerts:**
- OOS products being advertised (Amazon qty=0 + active campaign, Flipkart OOS listings, Blinkit inventory_days=0)

**Margin alerts:**
- True ROAS <2.0 critical
- TACoS >15% warning
- Margin erosion (high ad spend + high RTO = negative unit economics)

**Festival/Seasonal alerts:**
- Festival within 21 days → ramp up
- Seasonal product opportunity (sunscreen Apr-Jun, moisturizer Oct-Jan)

**Q-Commerce alerts:**
- Low fill rate on Blinkit (<80%)
- Low conversion rate vs benchmark (10-15%)

### 4. Aggregator (aggregator.py)
- `fetch_unified_snapshot(brand_id, days)` — fans out to all platform clients via `asyncio.gather`
- Each platform fetch wrapped in try/except (one failure doesn't block others)
- Reuses existing Redis cache layer
- For Zepto/Blinkit: pulls latest csv_uploads from DB

### 5. SSE Streaming Chat (routes.py)
**Pipeline per request:**
1. Load conversation history (last 20 messages) from DB
2. `aggregator.fetch_unified_snapshot()` — parallel fetch all platforms
3. `metrics.compute_derived_metrics()` — sync, fast
4. `recommendations.generate_alerts()` — sync, fast
5. `prompts.build_system_prompt()` — assemble grounded prompt
6. Anthropic `messages.stream()` → yield SSE chunks
7. Save user + assistant messages to DB, trim to 20

**Endpoints:**
- `POST /api/chat/{brand_id}/chat` — SSE streaming chat
- `GET /api/chat/{brand_id}/snapshot` — raw metrics + alerts (debug/frontend)
- `GET /api/chat/{brand_id}/conversations` — list conversations
- `DELETE /api/chat/{brand_id}/conversations/{id}` — delete conversation

### 6. India Context (static in prompts.py)
- Festival calendar: Diwali, Holi, Navratri, Mother's Day, Raksha Bandhan, IPL (Mar-May), Republic Day, Independence Day, Christmas
- CAC benchmarks: Skincare ₹300-500, Fashion ₹200-400, FMCG ₹100-250
- ROAS thresholds: >2.5 Meta, >3.0 Google, >4.0 Amazon
- Healthy TACoS: 8-12%
- RTO norms: <15% overall, <25% COD
- COD norm: 60-70% of Indian D2C orders
- Q-commerce conversion: 10-15% is strong
- Metro cities list for tier classification

## Implementation Order
1. `models.py` — all Pydantic models
2. `metrics.py` — pure functions, no I/O
3. `recommendations.py` — pure functions, no I/O
4. `prompts.py` — system prompt builder + India context
5. `aggregator.py` — parallel data fetching
6. `routes.py` — SSE endpoint + conversation CRUD
7. Register router in `app.py`

## Key Design Decisions
- **Prompt injection, not RAG** — all data injected into system prompt (fits in context at this scale)
- **Clients called as Python objects**, not internal HTTP — shares Redis cache, no network overhead
- **Conversations in PostgreSQL**, not Redis — persistent across sessions
- **Metrics/recommendations are sync pure functions** — trivially testable, fast
- **No new dependencies** — anthropic package already supports async streaming, FastAPI StreamingResponse handles SSE

## Verification
1. `poetry run uvicorn service.app:app --reload`
2. Hit `/api/chat/{brand_id}/snapshot` to verify aggregation + metrics + alerts
3. Hit `/api/chat/{brand_id}/chat` with SSE client to verify streaming
4. Check conversation persistence in DB
