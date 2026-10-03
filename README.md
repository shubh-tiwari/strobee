# Strobee — your AI growth team

**Strobedash** is the platform; **Strobee** is its first product: an AI growth team
for Indian D2C founders. Specialist agent "employees" read Shopify, Meta, Google,
Shiprocket, Amazon/Flipkart and Blinkit/Zepto together. They brief you every
morning, flag what's broken across channels, and move money only with your OK.

> "Your Meta says 2.6×. Your team says the true ROAS after RTO is 1.4×."

## How it looks

### Landing
![Landing page](docs/screenshots/landing.png)

### Pulse: what's happening
Vitals (true ROAS, contribution ROAS, revenue, RTO), the Chief-of-Staff briefing,
and every employee's status at a glance.

![Pulse](docs/screenshots/pulse.png)

### The Desk: what to do about it
Natural-language command bar ("have the media buyer pause anything under 1× ROAS")
plus a task board grouped by status. Each card can be done, dismissed or delegated.

![The Desk](docs/screenshots/desk.png)

### An employee's page
Every specialist has a page with an on-demand run and its open findings.
The roster: Attribution Analyst, Media Buyer, Logistics & RTO, Store & CRO,
Channels, Retention, and Brand Strategist.

![Attribution Analyst](docs/screenshots/team-attribution.png)

### Data room
Cross-channel KPIs, per-platform tabs, and rule-based alerts with fixes.

![Data room](docs/screenshots/dashboard.png)

### Ask your team (chat)
Streaming chat grounded in the brand's live snapshot, in English or Hinglish.

![Chat](docs/screenshots/chat.png)

### Market Scout (free lead magnet, no login)
![Market Scout](docs/screenshots/scout.png)

## Stack

| Layer    | Tech                                                             |
| -------- | ---------------------------------------------------------------- |
| Frontend | Next.js 16 + Tailwind v4 (Sage theme), `frontend/`               |
| Backend  | FastAPI + SQLAlchemy (async) + Alembic, `service/`               |
| LLM      | Anthropic SDK with tool use (agents, chat, Desk command bar)     |
| Data     | Postgres, Redis                                                  |
| Deploy   | Railway (API + Postgres), Vercel (frontend), Upstash Redis       |

## Run locally

```bash
# backend (needs Postgres + Redis running, and .env filled in)
poetry install
poetry run alembic upgrade head
poetry run uvicorn service.app:app --port 8001

# seed a fully-loaded demo brand (all channels + a standup run)
PYTHONPATH=. poetry run python scripts/seed_full.py
# login: demo@pulsenaturals.in / pulse123

# frontend (NEXT_PUBLIC_API_URL=http://localhost:8001 in frontend/.env.local)
cd frontend && npm install && npm run dev   # http://localhost:3000
```

The frontend must run on port 3000; the API's CORS allowlist doesn't include other ports.

## Docs

- [DEPLOYMENT.md](docs/DEPLOYMENT.md): production setup
- [AGENT_ARCHITECTURE.md](docs/AGENT_ARCHITECTURE.md): how the agent employees work
- [AGENT_METRICS.md](docs/AGENT_METRICS.md), [AGENT_EXPANSION_SURVEY.md](docs/AGENT_EXPANSION_SURVEY.md)
- Plans: [Store](docs/STORE_AGENT_PLAN.md), [Media Buyer](docs/MEDIA_BUYER_PLAN.md),
  [Marketplace](docs/MARKETPLACE_AGENT_PLAN.md), [Workflow automation](docs/WORKFLOW_AUTOMATION_PLAN.md)
