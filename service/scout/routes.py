"""
Public Market Scout lead magnet.

POST /api/scout/preview — NO auth. Give a category (and optionally a brand name +
competitors) and get a competitor/trend teaser. This is the cold acquisition surface:
the Scout needs zero customer data, so it can run before anyone signs up.

Guardrails (this is a public endpoint that spends money):
  - Email gate: a valid email is required — captures the lead (matches the "free +
    email gate" pricing posture) and is logged to audit_log (no dedicated leads table yet).
  - IP daily cap + global daily cap in Redis — bound cost / abuse.
"""

import re
from datetime import date
from typing import Optional

from fastapi import APIRouter, HTTPException, Request, Depends
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from service.database import get_db
from service.cache import get_redis
from service.agents.market_scout import run_market_scout
from service.agents.store import log_audit

router = APIRouter()

SCOUT_IP_DAILY_LIMIT = 5          # previews per IP per day
SCOUT_GLOBAL_DAILY_LIMIT = 300    # cost backstop across all IPs per day
_EMAIL_RE = re.compile(r"^[^@\s]+@[^@\s]+\.[^@\s]+$")


class ScoutPreviewRequest(BaseModel):
    email: str
    category: str
    brand_name: Optional[str] = None
    competitors: Optional[list[str]] = None


class ScoutPreview(BaseModel):
    headline: str
    preview: str
    sources: list[str] = []
    available: bool
    cta: str


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for", "")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def _rate_limit(request: Request) -> None:
    r = await get_redis()
    today = date.today().isoformat()

    ip_key = f"scout:ip:{_client_ip(request)}:{today}"
    n = await r.incr(ip_key)
    if n == 1:
        await r.expire(ip_key, 86400)
    if n > SCOUT_IP_DAILY_LIMIT:
        raise HTTPException(
            status_code=429,
            detail="Daily preview limit reached — start a free trial for unlimited scouting.",
        )

    g_key = f"scout:global:{today}"
    g = await r.incr(g_key)
    if g == 1:
        await r.expire(g_key, 86400)
    if g > SCOUT_GLOBAL_DAILY_LIMIT:
        raise HTTPException(
            status_code=503,
            detail="Scout is at capacity today — please try again tomorrow, or start a trial.",
        )


@router.post("/preview", response_model=ScoutPreview)
async def scout_preview(
    req: ScoutPreviewRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
):
    """Public, email-gated competitor/trend teaser for any category."""
    if not _EMAIL_RE.match((req.email or "").strip()):
        raise HTTPException(status_code=400, detail="A valid email is required.")
    if not (req.category or "").strip():
        raise HTTPException(status_code=400, detail="Category is required.")

    await _rate_limit(request)

    report = await run_market_scout(
        req.category.strip(), brand_name=req.brand_name, competitors=req.competitors
    )

    # Capture the lead — audit_log doubles as the lead log for now (brand_id=None).
    try:
        await log_audit(
            db,
            None,
            actor="lead",
            action="scout_preview",
            target=req.email.strip()[:200],
            detail={
                "category": req.category.strip(),
                "brand_name": req.brand_name,
                "available": report.available,
            },
        )
        await db.commit()
    except Exception:
        pass  # never fail the preview on a lead-logging hiccup

    teaser = report.intel[:600].rstrip()
    if len(report.intel) > 600:
        teaser += " …"

    return ScoutPreview(
        headline=report.headline,
        preview=teaser,
        sources=report.sources[:3],
        available=report.available,
        cta="Want the full scout + weekly competitor updates wired to your store? Start a free Strobee trial.",
    )
