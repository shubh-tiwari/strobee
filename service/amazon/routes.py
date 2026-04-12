from fastapi import APIRouter, HTTPException, Query
from service.amazon.client import AmazonClient
from service.amazon.models import (
    AmazonConnectRequest,
    AmazonAccountInsight,
    AmazonOrderSummary,
    AmazonProduct,
    AmazonAdCampaign,
)
from service.cache import cached, invalidate

router = APIRouter()


@router.post("/connect")
async def connect_amazon(req: AmazonConnectRequest):
    """Store Amazon seller credentials for a brand."""
    # TODO: store integration in DB (brand_id, platform='amazon', refresh_token, seller_id, marketplace_id)
    return {"status": "ok", "seller_id": req.seller_id, "marketplace_id": req.marketplace_id}


@router.get("/insights/{seller_id}", response_model=AmazonAccountInsight)
async def get_account_insights(
    seller_id: str,
    refresh_token: str = Query(...),
    marketplace_id: str = Query("A21TJRUUN4KGV"),
    days: int = Query(30, ge=7, le=90),
):
    """Full account snapshot: orders + inventory + ad campaigns."""
    client = AmazonClient(refresh_token, seller_id, marketplace_id)
    try:

        async def fetch():
            result = await client.get_account_insights(days)
            return result.model_dump()

        data = await cached(f"amazon:{seller_id}:{days}", 3600, fetch)
        return AmazonAccountInsight(**data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Amazon API error: {e}")
    finally:
        await client.close()


@router.get("/orders/{seller_id}", response_model=AmazonOrderSummary)
async def get_orders(
    seller_id: str,
    refresh_token: str = Query(...),
    marketplace_id: str = Query("A21TJRUUN4KGV"),
    days: int = Query(30, ge=7, le=90),
):
    """Get order summary for the last N days."""
    client = AmazonClient(refresh_token, seller_id, marketplace_id)
    try:
        return await client.get_orders(days)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Amazon Orders API error: {e}")
    finally:
        await client.close()


@router.get("/inventory/{seller_id}", response_model=list[AmazonProduct])
async def get_inventory(
    seller_id: str,
    refresh_token: str = Query(...),
    marketplace_id: str = Query("A21TJRUUN4KGV"),
):
    """Get active product listings and inventory levels."""
    client = AmazonClient(refresh_token, seller_id, marketplace_id)
    try:
        return await client.get_inventory()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Amazon Inventory API error: {e}")
    finally:
        await client.close()


@router.get("/ads/{seller_id}", response_model=list[AmazonAdCampaign])
async def get_ad_campaigns(
    seller_id: str,
    refresh_token: str = Query(...),
    marketplace_id: str = Query("A21TJRUUN4KGV"),
    days: int = Query(30, ge=7, le=90),
):
    """Get Sponsored Products campaign performance."""
    client = AmazonClient(refresh_token, seller_id, marketplace_id)
    try:
        return await client.get_ad_campaigns(days)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Amazon Ads API error: {e}")
    finally:
        await client.close()


@router.post("/invalidate-cache/{seller_id}")
async def invalidate_amazon_cache(seller_id: str):
    await invalidate(f"amazon:{seller_id}:*")
    return {"status": "ok"}
