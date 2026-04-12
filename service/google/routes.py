from fastapi import APIRouter, HTTPException, Query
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
        # TODO: store integration in DB (brand_id, platform='google', tokens, customer_id)
        return token_resp
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Google OAuth failed: {e}")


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


@router.get(
    "/campaigns/{customer_id}", response_model=list[GoogleCampaignMetric]
)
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
