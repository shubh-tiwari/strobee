# Strobee — your AI growth team

**Strobedash** is the platform; **Strobee** is its first product: an AI growth team
for Indian D2C founders. Specialist agent "employees" read Shopify, Meta, Google,
Shiprocket, Amazon/Flipkart and Blinkit/Zepto together. They brief you every
morning, flag what's broken across channels, and move money only with your OK.

> "Your Meta says 2.6×. Your team says the true ROAS after RTO is 1.4×."

## How the AI growth team works

The idea is simple: instead of giving founders another dashboard, give them a small
team that reads the dashboards for them and tells them what to do.

**1. Pull the data.** Data from each connected channel (Shopify, Meta, Google,
Shiprocket, marketplaces, Q-commerce CSVs) is fetched, cached, and merged into one
unified snapshot for the brand. A background job refreshes it every 6 hours. All the hard numbers like true ROAS after RTO, contribution
ROAS, CAC and RTO loss are calculated here in plain Python. The LLM never makes up
a number.

**2. Each employee looks at their area.** There are 7 specialists: Attribution, Media
Buyer, Logistics & RTO, Store & CRO, Channels, Retention and Brand Strategist. Each one
is a small module (`service/agents/`) that takes the snapshot, pulls out the facts it
cares about, and then does one short Claude call to turn those facts into a finding
written like a co-founder would say it. If the model call fails, the employee falls
back to a rule-based headline, so you still get the finding.

An employee can also *propose* an action, like "pause this campaign" or "move ₹1,500/day
from campaign A to B". Proposals are never executed directly.

**3. The Chief of Staff runs the standup.** Every 6 hours (or on demand) it runs all the employees, merges their
findings with the rule-based alerts, and turns everything into tasks on the board.
Each task has a dedup key, so the same problem doesn't show up twice, and tasks close
on their own once the problem goes away. Then it writes a short morning briefing for Pulse.

**4. You approve anything that moves money.** A proposal that fits under the daily spend
cap (₹2,000/day by default) becomes an "awaiting approval" card. Anything bigger becomes
a manual task for you to do yourself. Approved actions go through one executor
(`write_exec.py`) that checks the cap again and writes an audit log. Right now real
ad-platform writes are switched off until Meta/Google approve our write scopes, so
approvals run as a dry run.

**5. You run the team by talking to it.** The Desk's command bar and the chat both use
Claude tool use. Say "remind me to renegotiate Xpressbees rates on Friday" or "have the
media buyer check Meta every Monday" and it creates, assigns or schedules the task on
your board. These tools are low risk (no spend, easy to undo), so they skip the approval step.

So in short: **Pulse** tells you what's going on, **The Desk** is where you act on it,
and the **Data room** and **Chat** are there when you want to dig in yourself.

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
