from fastapi import APIRouter, HTTPException, Query
from service.meta.client import MetaAdsClient
from service.meta.models import (
    MetaConnectRequest,
    MetaTokenExchangeResponse,
    MetaAccountInsight,
    MetaCampaignInsight,
    MetaAdAccount,
)
from service.cache import cached, invalidate

router = APIRouter()


@router.post("/connect", response_model=MetaTokenExchangeResponse)
async def connect_meta(req: MetaConnectRequest):
    """Exchange short-lived token for long-lived token and store integration."""
    try:
        token_resp = await MetaAdsClient.exchange_token(req.short_lived_token)
        # TODO: store integration in DB (brand_id, platform='meta', access_token, account_id)
        return token_resp
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Meta token exchange failed: {e}")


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


@router.get(
    "/campaign/{campaign_id}/insights", response_model=MetaCampaignInsight
)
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
    return {"status": "ok", "message": f"Cache invalidated for account {account_id}"}
