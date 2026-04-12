from fastapi import APIRouter, HTTPException, Query
from service.flipkart.client import FlipkartClient
from service.flipkart.models import (
    FlipkartConnectRequest,
    FlipkartAccountInsight,
    FlipkartOrderSummary,
    FlipkartListing,
    FlipkartAdCampaign,
)
from service.cache import cached, invalidate

router = APIRouter()


@router.post("/connect")
async def connect_flipkart(req: FlipkartConnectRequest):
    """Store Flipkart seller API credentials."""
    # TODO: store integration in DB (brand_id, platform='flipkart', client_id, client_secret)
    return {"status": "ok", "brand_id": req.brand_id}


@router.get("/insights", response_model=FlipkartAccountInsight)
async def get_account_insights(
    client_id: str = Query(...),
    client_secret: str = Query(...),
    days: int = Query(30, ge=7, le=90),
):
    """Full Flipkart account snapshot: orders + listings + ads."""
    client = FlipkartClient(client_id, client_secret)
    try:

        async def fetch():
            result = await client.get_account_insights(days)
            return result.model_dump()

        cache_key = f"flipkart:{client_id}:{days}"
        data = await cached(cache_key, 3600, fetch)
        return FlipkartAccountInsight(**data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Flipkart API error: {e}")
    finally:
        await client.close()


@router.get("/orders", response_model=FlipkartOrderSummary)
async def get_orders(
    client_id: str = Query(...),
    client_secret: str = Query(...),
    days: int = Query(30, ge=7, le=90),
):
    """Get order summary."""
    client = FlipkartClient(client_id, client_secret)
    try:
        _, summary = await client.get_orders(days)
        return summary
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Flipkart Orders error: {e}")
    finally:
        await client.close()


@router.get("/listings", response_model=list[FlipkartListing])
async def get_listings(
    client_id: str = Query(...),
    client_secret: str = Query(...),
):
    """Get product listings with stock levels."""
    client = FlipkartClient(client_id, client_secret)
    try:
        return await client.get_listings()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Flipkart Listings error: {e}")
    finally:
        await client.close()


@router.get("/ads", response_model=list[FlipkartAdCampaign])
async def get_ad_campaigns(
    client_id: str = Query(...),
    client_secret: str = Query(...),
):
    """Get Flipkart PLA/PCA ad campaign performance."""
    client = FlipkartClient(client_id, client_secret)
    try:
        return await client.get_ad_campaigns()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Flipkart Ads error: {e}")
    finally:
        await client.close()


@router.post("/invalidate-cache")
async def invalidate_flipkart_cache(client_id: str = Query(...)):
    await invalidate(f"flipkart:{client_id}:*")
    return {"status": "ok"}
