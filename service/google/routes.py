"""
Google Ads API routes — OAuth callback, insights, campaigns, keywords.
"""

from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from service.database import get_db
from service.config import get_settings
from service.auth.deps import get_current_brand
from service.db.crud import upsert_integration
from service.reports.trigger import maybe_fire_welcome_report
from service.google.client import GoogleAdsClient
from service.google.models import (
    GoogleConnectRequest,
    GoogleTokenResponse,
    GoogleAccountInsight,
    GoogleKeywordMetric,
    GoogleCampaignMetric,
)
from service.cache import cached, invalidate

router = APIRouter()


@router.post("/connect", response_model=GoogleTokenResponse)
async def connect_google(req: GoogleConnectRequest):
    """Exchange OAuth code for access + refresh tokens."""
    try:
        token_resp = await GoogleAdsClient.exchange_code(req.code, req.redirect_uri)
        return token_resp
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Google OAuth failed: {e}")


@router.get("/auth/callback")
async def google_oauth_callback(
    code: str = Query(...),
    state: str = Query(""),
    db: AsyncSession = Depends(get_db),
):
    """
    Google redirects here after user approves.
    Exchange code for access + refresh tokens, save to DB.
    """
    settings = get_settings()
    brand_id = state

    if not brand_id:
        raise HTTPException(status_code=400, detail="Missing state (brand_id)")

    try:
        redirect_uri = f"{settings.app_url}/api/google/auth/callback"
        token_resp = await GoogleAdsClient.exchange_code(code, redirect_uri)

        # Save tokens to DB
        await upsert_integration(
            db, brand_id, "google",
            access_token=token_resp.access_token,
            refresh_token=token_resp.refresh_token,
        )
        await maybe_fire_welcome_report(db, brand_id)

        # Close popup and refresh parent
        from fastapi.responses import HTMLResponse
        frontend_url = settings.frontend_url
        return HTMLResponse(f"""
        <html><body>
        <script>
          if (window.opener) {{ window.opener.location.reload(); window.close(); }}
          else {{ window.location.href = '{frontend_url}/connect?google=connected'; }}
        </script>
        <p>Google Ads connected! This window will close automatically.</p>
        </body></html>
        """)

    except Exception as e:
        from fastapi.responses import HTMLResponse
        frontend_url = get_settings().frontend_url
        return HTMLResponse(f"""
        <html><body>
        <script>
          if (window.opener) {{ window.opener.location.reload(); window.close(); }}
          else {{ window.location.href = '{frontend_url}/connect?google=failed'; }}
        </script>
        <p>Google Ads connection failed: {str(e)}</p>
        </body></html>
        """)


@router.get("/insights/{customer_id}", response_model=GoogleAccountInsight)
async def get_account_insights(
    customer_id: str,
    refresh_token: str = Query(...),
    days: int = Query(30, ge=7, le=90),
):
    """Get account-level insights with campaign breakdown."""
    try:
        client = GoogleAdsClient(refresh_token, customer_id)

        async def fetch():
            result = client.get_account_insights(days)
            return result.model_dump()

        data = await cached(f"google:{customer_id}:{days}", 3600, fetch)
        return GoogleAccountInsight(**data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Google Ads API error: {e}")


@router.get("/keywords/{customer_id}", response_model=list[GoogleKeywordMetric])
async def get_keyword_performance(
    customer_id: str,
    refresh_token: str = Query(...),
    days: int = Query(30, ge=7, le=90),
    limit: int = Query(50, ge=10, le=200),
):
    """Get top keywords by spend."""
    try:
        client = GoogleAdsClient(refresh_token, customer_id)
        return client.get_keyword_performance(days, limit)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Google Ads API error: {e}")


@router.get("/campaigns/{customer_id}", response_model=list[GoogleCampaignMetric])
async def get_campaigns(
    customer_id: str,
    refresh_token: str = Query(...),
    days: int = Query(30, ge=7, le=90),
):
    """Get all campaign performance metrics."""
    try:
        client = GoogleAdsClient(refresh_token, customer_id)
        return client.get_campaign_performance(days)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Google Ads API error: {e}")


@router.post("/invalidate-cache/{customer_id}")
async def invalidate_google_cache(customer_id: str):
    await invalidate(f"google:{customer_id}:*")
    return {"status": "ok"}
