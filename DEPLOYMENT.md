# Strobee — Deployment Guide

Deploy Strobee to production using Railway (backend + DB) + Vercel (frontend) + Upstash (Redis).

**Estimated monthly cost:** ~₹850/mo at 0 users, scales to ~₹20K at 100 users.

---

## Prerequisites

- GitHub account
- Credit/debit card (for Railway + domain)
- Node.js 18+ and Python 3.11+ locally (you already have these)

---

## Step 1: Push to GitHub

```bash
cd /Users/shubham/projects/ml_tasks/llm_tracking/adgrow

# Initialize git (if not already)
git init
git add .
git commit -m "Strobee MVP — ready for deployment"

# Create private GitHub repo and push
gh repo create strobee --private --source=. --push
```

If you don't have `gh` CLI:
1. Go to github.com → New Repository → Name: `strobee` → Private → Create
2. Then:
```bash
git remote add origin https://github.com/YOUR_USERNAME/strobee.git
git branch -M main
git push -u origin main
```

---

## Step 2: Set Up Upstash Redis (free)

1. Go to [console.upstash.com](https://console.upstash.com)
2. Sign up (GitHub login works)
3. Click **Create Database**
   - Name: `strobee-redis`
   - Region: **Asia Pacific (Mumbai)** ← important for latency
   - Type: Regional
4. After creation, copy the **Redis URL** from the dashboard
   - It looks like: `rediss://default:xxxxx@apn1-xxxxx.upstash.io:6379`
   - Note: it's `rediss://` (with double s) for TLS

Save this URL — you'll need it in Step 4.

---

## Step 3: Set Up Railway (backend + PostgreSQL)

### 3a. Create Railway project

1. Go to [railway.app](https://railway.app)
2. Sign up with GitHub
3. Click **New Project** → **Deploy from GitHub repo**
4. Select your `strobee` repo
5. Railway will detect it — **don't deploy yet**, configure first

### 3b. Add PostgreSQL

1. In your Railway project, click **+ New** → **Database** → **PostgreSQL**
2. Railway auto-provisions it and creates a `DATABASE_URL` variable
3. Click on the PostgreSQL service → **Variables** → copy the `DATABASE_URL`
   - It looks like: `postgresql://postgres:xxxxx@xxxx.railway.internal:5432/railway`
   - **Important:** Add `+asyncpg` after `postgresql` for your app:
     `postgresql+asyncpg://postgres:xxxxx@xxxx.railway.internal:5432/railway`

### 3c. Configure the backend service

Click on your backend service (the one from GitHub), then:

**Settings tab:**
- Root Directory: `/` (leave empty, project root)
- Build Command:
  ```
  pip install poetry && poetry install --no-root
  ```
- Start Command:
  ```
  poetry run alembic upgrade head && poetry run uvicorn service.app:app --host 0.0.0.0 --port $PORT
  ```
  > The `alembic upgrade head` step applies any pending schema migrations
  > **before** the app starts. Without it, new code that depends on new columns
  > will crash against the old schema on boot.

**Variables tab — add these:**

```
DATABASE_URL=postgresql+asyncpg://postgres:xxxxx@xxxx.railway.internal:5432/railway
REDIS_URL=rediss://default:xxxxx@apn1-xxxxx.upstash.io:6379
JWT_SECRET=<generate: python -c "import secrets; print(secrets.token_urlsafe(32))">
ENCRYPTION_KEY=<generate: python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())">
ANTHROPIC_API_KEY=sk-ant-your-key-here
RESEND_API_KEY=re_your-key-here
REPORT_FROM_EMAIL=reports@strobdash.com
```

> **IMPORTANT:** Generate NEW values for JWT_SECRET and ENCRYPTION_KEY for production.
> Do NOT copy the values from your local .env file.

### 3d. Deploy

1. Click **Deploy** (or it auto-deploys on push)
2. Wait 2-3 minutes for build
3. Railway gives you a URL like: `strobee-production.up.railway.app`
4. Test it: visit `https://strobee-production.up.railway.app/health`
   - Should return: `{"status": "ok"}`

### 3e. Generate a public domain (optional)

1. Click on backend service → **Settings** → **Networking**
2. Click **Generate Domain** or add custom domain `api.strobdash.com`

---

## Step 4: Set Up Vercel (frontend)

### 4a. Import project

1. Go to [vercel.com](https://vercel.com)
2. Sign up with GitHub
3. Click **Add New** → **Project** → Import your `strobee` repo
4. Configure:
   - **Root Directory:** `frontend`
   - **Framework Preset:** Next.js (auto-detected)

### 4b. Set environment variable

In the Vercel project settings → Environment Variables:

```
NEXT_PUBLIC_API_URL=https://strobee-production.up.railway.app
```

Replace with your actual Railway backend URL.

### 4c. Deploy

1. Click **Deploy**
2. Wait 1-2 minutes
3. Vercel gives you: `strobee.vercel.app`
4. Test it: visit `https://strobee.vercel.app` — should see the login page

---

## Step 5: Custom Domain

### 5a. Buy domain

Buy `strobdash.com` from one of:
- [Cloudflare Registrar](https://www.cloudflare.com/products/registrar/) (cheapest, no markup)
- [Namecheap](https://www.namecheap.com)
- [GoDaddy](https://www.godaddy.com)

Cost: ~₹500-800/year for a `.in` domain.

### 5b. DNS setup

Add these DNS records at your domain registrar:

| Type  | Name  | Value                                    | Purpose                    |
|-------|-------|------------------------------------------|----------------------------|
| A     | @     | 76.76.21.21                              | strobdash.com → Vercel        |
| CNAME | www   | cname.vercel-dns.com                     | www.strobdash.com → Vercel    |
| CNAME | app   | cname.vercel-dns.com                     | app.strobdash.com → Vercel    |
| CNAME | api   | strobee-production.up.railway.app        | api.strobdash.com → Railway   |

**Domain strategy:**
- `strobdash.com` / `www.strobdash.com` → Landing page (public, no login)
- `app.strobdash.com` → Dashboard, chat, settings (logged-in users)
- `api.strobdash.com` → Backend API

All three frontend domains serve the same Next.js app. The routing handles what's public vs protected.

### 5c. Connect domains to services

**Vercel:**
1. Project Settings → Domains → Add all three:
   - `strobdash.com`
   - `www.strobdash.com`
   - `app.strobdash.com`
2. Vercel auto-provisions SSL certificates for each

**Railway:**
1. Backend service → Settings → Networking → Custom Domain → Add `api.strobdash.com`
2. Railway auto-provisions SSL certificate

### 5d. Update environment variables

**Vercel** — update:
```
NEXT_PUBLIC_API_URL=https://api.strobdash.com
```

**Railway** — CORS already allows all domains:
- `https://strobdash.com`
- `https://www.strobdash.com`
- `https://app.strobdash.com`
- `https://strobee.vercel.app`

### 5e. Redeploy both

Vercel: Redeploy (or push a commit)
Railway: Auto-redeploys on variable change

---

## Step 6: Set Up Email (Resend)

### 6a. Create Resend account

1. Go to [resend.com](https://resend.com)
2. Sign up
3. Go to **API Keys** → Create API Key → Copy it
4. Add to Railway env vars as `RESEND_API_KEY`

### 6b. Verify your domain

1. In Resend dashboard → **Domains** → Add Domain → `strobdash.com`
2. Resend gives you DNS records to add:

| Type | Name                          | Value                    |
|------|-------------------------------|--------------------------|
| TXT  | resend._domainkey.strobdash.com  | (provided by Resend)     |
| TXT  | strobdash.com                    | (SPF record from Resend) |

3. Add these records in your domain registrar's DNS settings
4. Wait 5-30 minutes for DNS propagation
5. Click **Verify** in Resend dashboard

Now emails from `reports@strobdash.com` will land in inbox, not spam.

---

## Step 7: Seed the Database

After Railway backend is running, seed the mock data for testing:

```bash
# Replace with your actual Railway URL
curl -X POST https://api.strobdash.com/api/mock/seed
```

Test login:
```bash
curl -s https://api.strobdash.com/auth/login \
  -H "Content-Type: application/json" \
  -d '{"email":"founder@glowbite.in","password":"glowbite123"}'
```

Should return JWT tokens.

---

## Step 8: Verify Everything Works

### Checklist

```
[ ] Health check: https://api.strobdash.com/health → {"status": "ok"}
[ ] Frontend loads: https://app.strobdash.com → login page with Strobee bee logo
[ ] Signup works: create a new account
[ ] Login works: login with test account
[ ] Chat works: send a message, get streaming response
[ ] Plan API works: GET /api/billing/plan returns plan info
[ ] Report settings: GET /api/reports/settings returns settings
[ ] Email test: trigger a manual report (see below)
```

### Manual report test

SSH/exec into Railway or run locally pointed at prod DB:
```bash
curl -X POST https://api.strobdash.com/api/mock/seed
# Then use the test script from the testing guide to trigger a report
```

---

## Post-Deployment

### Auto-deploy on git push

Both Railway and Vercel auto-deploy when you push to `main`:

```bash
git add .
git commit -m "fix: update something"
git push origin main
# → Railway rebuilds backend in ~2 min
# → Vercel rebuilds frontend in ~1 min
```

### Monitoring

**Railway dashboard** shows:
- CPU/memory usage
- Logs (click on service → View Logs)
- Deploy history

**Vercel dashboard** shows:
- Request metrics
- Error logs
- Build logs

### Logs

View backend logs:
```bash
# Install Railway CLI
npm install -g @railway/cli
railway login
railway logs
```

Or just use the Railway web dashboard → Service → Logs.

### Scaling

When you need more power:

| What | When | How |
|------|------|-----|
| Backend RAM | >50 concurrent users | Railway: increase instance size in Settings |
| Database | >1GB data | Railway: auto-scales, or upgrade plan |
| Redis | >10K commands/day | Upstash: upgrade to Pro ($10/mo) |
| Frontend | >100K page views/mo | Vercel: unlikely to need upgrade on free tier |

---

## Cost Summary

| Service | Free Tier | When You Pay | Cost |
|---------|-----------|--------------|------|
| Vercel | 100GB bandwidth, unlimited deploys | >100GB/mo | $20/mo |
| Railway Backend | $5 free credit/mo | From day 1 (small amount) | ~$5/mo |
| Railway PostgreSQL | Included in credit | From day 1 | ~$5/mo |
| Upstash Redis | 10K commands/day | >10K commands/day | $10/mo |
| Resend | 3K emails/month | >3K emails/mo | $20/mo |
| Domain (.in) | — | Annual | ~₹500/year |
| Anthropic API | Pay per use | From first chat message | ~$5-15/mo early |
| **Total at 0 users** | | | **~₹850/mo** |
| **Total at 100 users** | | | **~₹20,000/mo** |

---

## Security Checklist for Production

```
[x] HTTPS — Railway and Vercel auto-provision SSL
[x] Tokens encrypted at rest — Fernet encryption in DB
[x] CORS locked — only app.strobdash.com allowed
[x] Brute force protection — 10 login attempts/IP/15min
[x] .gitignore — .env excluded from git
[x] Strong JWT secret — 32-byte random
[ ] Generate NEW secrets for production (don't reuse local dev keys)
[ ] Set strong PostgreSQL password (Railway does this automatically)
[ ] Remove /api/mock/seed endpoint before real users join (or protect it)
```

---

## Troubleshooting

### Backend won't start on Railway

Check logs. Common issues:
- Missing environment variable → add it in Railway Variables tab
- Port issue → make sure start command uses `$PORT` not a hardcoded port
- Python version → Railway uses the version from `pyproject.toml` (>=3.11)

### Frontend can't reach backend

- Check `NEXT_PUBLIC_API_URL` in Vercel → must match Railway URL exactly
- Check CORS in `service/app.py` → must include the Vercel/custom domain
- Check Railway networking → must have a public domain enabled

### Database tables not created / "relation does not exist"

Schema is managed by **Alembic** (not `create_all` anymore). On each deploy,
Railway's start command runs `alembic upgrade head` before the app boots.

If tables are missing:
1. Check Railway logs for the migration output — look for `Running upgrade ... -> ...`.
2. Verify the Start Command includes `alembic upgrade head && ...` (see Step 3b above).
3. Verify `DATABASE_URL` format includes `+asyncpg`.
4. For a fresh DB, `alembic upgrade head` runs the full baseline from scratch.

### One-time Alembic bootstrap (when migrating an existing DB onto Alembic)

If your production DB already has tables (created by the old `create_all` path)
**before** Alembic was introduced, you need to tell Alembic "these tables exist,
don't try to re-create them" by stamping it to the **baseline** revision (NOT
`head` — `head` moves forward as new migrations land, and stamping to `head`
would skip pending migrations):

```bash
# Run once from Railway shell (or local with prod DATABASE_URL)
poetry run alembic stamp c6101a170b7e
```

`c6101a170b7e` is the baseline revision. This inserts a row in the
`alembic_version` table marking the DB as being at the baseline. The next
`alembic upgrade head` will then apply every migration added after it
(e.g. the brand-segmentation columns).

**This is a one-time step — do it BEFORE your first deploy that includes Alembic.**
After that, the Start Command handles everything.

### Emails going to spam

- Verify domain in Resend (Step 6b)
- Check DNS records propagated: `dig TXT strobdash.com`
- Resend free tier sends from shared IP — domain verification helps deliverability

### Redis connection errors

- Upstash uses TLS — URL must start with `rediss://` (double s)
- Check the URL in Railway env vars matches exactly what Upstash shows
