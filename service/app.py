import asyncio
from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from service.database import engine


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Schema is managed by Alembic — not by Base.metadata.create_all.
    # Every deploy must run `alembic upgrade head` BEFORE the app starts.
    # On Railway this is configured in the start command (see docs/DEPLOYMENT.md).
    # Locally: `poetry run alembic upgrade head`

    # Start background tasks
    from service.cron.sync import run_sync_loop
    from service.cron.insights import run_insights_loop
    from service.cron.reports import run_report_loop

    sync_task = asyncio.create_task(run_sync_loop())
    insights_task = asyncio.create_task(run_insights_loop())
    report_task = asyncio.create_task(run_report_loop())

    yield

    # Shutdown: cancel background tasks + dispose engine
    sync_task.cancel()
    insights_task.cancel()
    report_task.cancel()
    await engine.dispose()


app = FastAPI(
    title="Strobee — The Pulse of Your Brand",
    description="Backend APIs for Indian D2C brand growth intelligence",
    version="0.2.0",
    lifespan=lifespan,
)

ALLOWED_ORIGINS = [
    "http://localhost:3000",         # Next.js dev
    "http://localhost:8001",         # API dev
    "https://strobdash.com",         # Root domain
    "https://www.strobdash.com",     # WWW
    "https://app.strobdash.com",     # App subdomain
    "https://strobee.vercel.app",    # Vercel default
]

app.add_middleware(
    CORSMiddleware,
    allow_origins=ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type"],
)


@app.get("/health")
async def health():
    return {"status": "ok"}


# ── Import ORM models so create_all picks them up ───────────────────────────
import service.db.models  # noqa: F401

# ── Public routes (no auth) ──────────────────────────────────────────────────
from service.auth.routes import router as auth_router
from service.mock.routes import router as mock_router
from service.scout.routes import router as scout_router

app.include_router(auth_router, prefix="/auth", tags=["Auth"])
app.include_router(mock_router, prefix="/api/mock", tags=["Mock"])
# Public Market Scout lead magnet — no auth (email-gated + rate-limited internally).
app.include_router(scout_router, prefix="/api/scout", tags=["Scout (public)"])

# ── Protected routes ─────────────────────────────────────────────────────────
from service.integrations.routes import router as integrations_router
from service.shopify.routes import router as shopify_router
from service.meta.routes import router as meta_router
from service.google.routes import router as google_router
from service.amazon.routes import router as amazon_router
from service.flipkart.routes import router as flipkart_router
from service.zepto.routes import router as zepto_router
from service.blinkit.routes import router as blinkit_router
from service.logistics.routes import router as logistics_router
from service.chat.routes import router as chat_router
from service.agents.routes import router as agents_router
from service.unified.routes import router as unified_router
from service.billing.routes import router as billing_router
from service.reports.routes import router as reports_router
from service.brand.routes import router as brand_router

app.include_router(integrations_router, prefix="/api/integrations", tags=["Integrations"])
app.include_router(shopify_router, prefix="/api/shopify", tags=["Shopify"])
app.include_router(meta_router, prefix="/api/meta", tags=["Meta Ads"])
app.include_router(google_router, prefix="/api/google", tags=["Google Ads"])
app.include_router(amazon_router, prefix="/api/amazon", tags=["Amazon"])
app.include_router(flipkart_router, prefix="/api/flipkart", tags=["Flipkart"])
app.include_router(zepto_router, prefix="/api/zepto", tags=["Zepto"])
app.include_router(blinkit_router, prefix="/api/blinkit", tags=["Blinkit"])
app.include_router(logistics_router, prefix="/api/logistics", tags=["Logistics"])
app.include_router(chat_router, prefix="/api/chat", tags=["Chat"])
app.include_router(agents_router, prefix="/api/agents", tags=["Agents"])
app.include_router(unified_router, prefix="/api/unified", tags=["Unified"])
app.include_router(billing_router, prefix="/api/billing", tags=["Billing"])
app.include_router(reports_router, prefix="/api", tags=["Reports"])
app.include_router(brand_router, prefix="/api/brand", tags=["Brand"])
