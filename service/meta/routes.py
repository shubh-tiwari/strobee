"""
Meta Ads API routes — OAuth callback, insights, campaign details.
"""

from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, HTTPException, Query, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from service.database import get_db
from service.meta.client import MetaAdsClient
from service.meta.models import (
    MetaConnectRequest,
    MetaTokenExchangeResponse,
    MetaAccountInsight,
    MetaCampaignInsight,
    MetaAdAccount,
)
from service.cache import cached, invalidate
from service.config import get_settings
from service.db.crud import upsert_integration
from service.reports.trigger import maybe_fire_welcome_report

router = APIRouter()


@router.post("/connect", response_model=MetaTokenExchangeResponse)
async def connect_meta(req: MetaConnectRequest):
    """Exchange short-lived token for long-lived token."""
    try:
        token_resp = await MetaAdsClient.exchange_token(req.short_lived_token)
        return token_resp
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Meta token exchange failed: {e}")


@router.get("/auth/callback")
async def meta_oauth_callback(
    code: str = Query(...),
    state: str = Query(""),
    db: AsyncSession = Depends(get_db),
):
    """
    Meta redirects here after user approves.
    Exchange code for short-lived token → long-lived token → save to DB.
    """
    settings = get_settings()
    brand_id = state  # brand_id passed via state param during OAuth initiation

    if not brand_id:
        raise HTTPException(status_code=400, detail="Missing state (brand_id)")

    try:
        # Step 1: Exchange code for short-lived token
        import httpx
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.get(
                "https://graph.facebook.com/v21.0/oauth/access_token",
                params={
                    "client_id": settings.meta_app_id,
                    "client_secret": settings.meta_app_secret,
                    "redirect_uri": f"{settings.app_url}/api/meta/auth/callback",
                    "code": code,
                },
            )
            resp.raise_for_status()
            short_lived_token = resp.json()["access_token"]

        # Step 2: Exchange for long-lived token (60 days)
        token_resp = await MetaAdsClient.exchange_token(short_lived_token)

        # Step 3: Get the user's ad accounts to find the account_id
        meta_client = MetaAdsClient(token_resp.access_token)
        try:
            accounts = await meta_client.get_ad_accounts()
            account_id = accounts[0].account_id if accounts else None
        finally:
            await meta_client.close()

        # Step 4: Save to DB
        await upsert_integration(
            db, brand_id, "meta",
            access_token=token_resp.access_token,
            account_id=account_id,
            token_expiry=datetime.now(timezone.utc) + timedelta(days=60),
        )
        await maybe_fire_welcome_report(db, brand_id)

        from fastapi.responses import HTMLResponse
        frontend_url = settings.frontend_url
        return HTMLResponse(f"""
        <html><body>
        <script>
          if (window.opener) {{ window.opener.location.reload(); window.close(); }}
          else {{ window.location.href = '{frontend_url}/connect?meta=connected'; }}
        </script>
        <p>Meta Ads connected! This window will close automatically.</p>
        </body></html>
        """)

    except Exception as e:
        from fastapi.responses import HTMLResponse
        frontend_url = get_settings().frontend_url
        return HTMLResponse(f"""
        <html><body>
        <script>
          if (window.opener) {{ window.opener.location.reload(); window.close(); }}
          else {{ window.location.href = '{frontend_url}/connect?meta=failed'; }}
        </script>
        <p>Meta connection failed. This window will close.</p>
        </body></html>
        """)


@router.get("/accounts", response_model=list[MetaAdAccount])
async def list_ad_accounts(access_token: str = Query(...)):
    """List all ad accounts accessible with this token."""
    client = MetaAdsClient(access_token)
    try:
        return await client.get_ad_accounts()
    finally:
        await client.close()


@router.get("/insights/{account_id}", response_model=MetaAccountInsight)
async def get_account_insights(
    account_id: str,
    access_token: str = Query(...),
    days: int = Query(30, ge=7, le=90),
):
    """Get account-level insights with campaign breakdown."""
    client = MetaAdsClient(access_token)
    try:
        async def fetch():
            result = await client.get_account_insights(account_id, days)
            return result.model_dump()

        data = await cached(f"meta:{account_id}:{days}", 3600, fetch)
        return MetaAccountInsight(**data)
    finally:
        await client.close()


@router.get("/campaign/{campaign_id}/insights", response_model=MetaCampaignInsight)
async def get_campaign_insights(
    campaign_id: str,
    access_token: str = Query(...),
    days: int = Query(30, ge=7, le=90),
):
    """Get detailed insights for a single campaign."""
    client = MetaAdsClient(access_token)
    try:
        return await client.get_campaign_insights(campaign_id, days)
    finally:
        await client.close()


@router.post("/invalidate-cache/{account_id}")
async def invalidate_meta_cache(account_id: str):
    """Manually invalidate cached Meta data for an account."""
    await invalidate(f"meta:{account_id}:*")
    return {"status": "ok"}
