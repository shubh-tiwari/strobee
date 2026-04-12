"""
Shopify API routes — OAuth flow, order/product/customer endpoints, webhooks.
"""

from fastapi import APIRouter, HTTPException, Query, Request
from service.shopify.client import ShopifyClient
from service.shopify.models import (
    ShopifyConnectRequest,
    ShopifyOAuthCallback,
    ShopifyInsight,
    ShopifyOrderSummary,
    ShopifyTopSKU,
    ShopifyCityBreakdown,
    ShopifyWeeklyTrend,
    ShopifyDailyTrend,
    ShopifyProduct,
    ShopifyCustomerSummary,
)
from service.cache import cached, invalidate
from service.config import get_settings

router = APIRouter()


# ─── OAuth Flow ──────────────────────────────────────────────────────────────


@router.post("/auth/install")
async def install_shopify(req: ShopifyConnectRequest):
    """
    Step 1: Generate the Shopify OAuth install URL.
    Frontend redirects the user to this URL.
    """
    settings = get_settings()
    redirect_uri = f"{settings.app_url}/api/shopify/auth/callback"
    install_url = ShopifyClient.get_install_url(req.shop_domain, redirect_uri)
    return {"install_url": install_url, "shop_domain": req.shop_domain}


@router.get("/auth/callback")
async def shopify_oauth_callback(
    code: str = Query(...),
    shop: str = Query(...),
    hmac: str = Query(...),
    timestamp: str = Query(...),
):
    """
    Step 2: Shopify redirects here after merchant approves.
    Exchange code for permanent access token.
    """
    try:
        access_token = await ShopifyClient.exchange_code(shop, code)
        # TODO: store integration in DB (brand_id from state param, platform='shopify',
        #       access_token, shop_domain=shop)

        # Register order webhook for cache invalidation
        settings = get_settings()
        client = ShopifyClient(shop, access_token)
        try:
            webhook_url = f"{settings.app_url}/api/shopify/webhooks/orders"
            await client.register_order_webhook(webhook_url)
        finally:
            await client.close()

        return {
            "status": "ok",
            "shop_domain": shop,
            "message": "Shopify connected successfully",
        }
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Shopify OAuth failed: {e}")


# ─── Data Endpoints ──────────────────────────────────────────────────────────


@router.get("/insights/{shop_domain}", response_model=ShopifyInsight)
async def get_full_insight(
    shop_domain: str,
    access_token: str = Query(...),
    days: int = Query(30, ge=7, le=90),
):
    """Full Shopify snapshot: orders, SKUs, cities, trends, customers."""
    client = ShopifyClient(shop_domain, access_token)
    try:

        async def fetch():
            result = await client.get_full_insight(days)
            return result.model_dump()

        data = await cached(f"shopify:{shop_domain}:{days}", 3600, fetch)
        return ShopifyInsight(**data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Shopify API error: {e}")
    finally:
        await client.close()


@router.get("/orders/{shop_domain}", response_model=ShopifyOrderSummary)
async def get_order_summary(
    shop_domain: str,
    access_token: str = Query(...),
    days: int = Query(30, ge=7, le=90),
):
    """Order summary with COD/prepaid split, returns, revenue growth."""
    client = ShopifyClient(shop_domain, access_token)
    try:
        return await client.get_order_summary(days, previous_days=days)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Shopify Orders error: {e}")
    finally:
        await client.close()


@router.get("/top-skus/{shop_domain}", response_model=list[ShopifyTopSKU])
async def get_top_skus(
    shop_domain: str,
    access_token: str = Query(...),
    days: int = Query(30, ge=7, le=90),
    limit: int = Query(20, ge=5, le=50),
):
    """Top-selling SKUs by revenue with return rates."""
    client = ShopifyClient(shop_domain, access_token)
    try:
        return await client.get_top_skus(days, limit)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Shopify SKU error: {e}")
    finally:
        await client.close()


@router.get("/cities/{shop_domain}", response_model=list[ShopifyCityBreakdown])
async def get_city_breakdown(
    shop_domain: str,
    access_token: str = Query(...),
    days: int = Query(30, ge=7, le=90),
):
    """Orders by city with COD/prepaid split per city."""
    client = ShopifyClient(shop_domain, access_token)
    try:
        return await client.get_city_breakdown(days)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Shopify City error: {e}")
    finally:
        await client.close()


@router.get("/trends/weekly/{shop_domain}", response_model=list[ShopifyWeeklyTrend])
async def get_weekly_trends(
    shop_domain: str,
    access_token: str = Query(...),
    days: int = Query(30, ge=7, le=90),
):
    """Weekly revenue and order trends."""
    client = ShopifyClient(shop_domain, access_token)
    try:
        return await client.get_weekly_trends(days)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Shopify Trends error: {e}")
    finally:
        await client.close()


@router.get("/trends/daily/{shop_domain}", response_model=list[ShopifyDailyTrend])
async def get_daily_trends(
    shop_domain: str,
    access_token: str = Query(...),
    days: int = Query(30, ge=7, le=90),
):
    """Daily revenue and order trends."""
    client = ShopifyClient(shop_domain, access_token)
    try:
        return await client.get_daily_trends(days)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Shopify Trends error: {e}")
    finally:
        await client.close()


@router.get("/products/{shop_domain}", response_model=list[ShopifyProduct])
async def get_products(
    shop_domain: str,
    access_token: str = Query(...),
    limit: int = Query(50, ge=10, le=250),
):
    """Product catalog with inventory levels."""
    client = ShopifyClient(shop_domain, access_token)
    try:
        return await client.get_products(limit)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Shopify Products error: {e}")
    finally:
        await client.close()


@router.get("/customers/{shop_domain}", response_model=ShopifyCustomerSummary)
async def get_customer_summary(
    shop_domain: str,
    access_token: str = Query(...),
    days: int = Query(30, ge=7, le=90),
):
    """Customer metrics: new vs returning, repeat rate, LTV."""
    client = ShopifyClient(shop_domain, access_token)
    try:
        return await client.get_customer_summary(days)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Shopify Customer error: {e}")
    finally:
        await client.close()


# ─── Webhook ─────────────────────────────────────────────────────────────────


@router.post("/webhooks/orders")
async def shopify_order_webhook(request: Request):
    """
    Receives Shopify order/create webhook.
    Invalidates cache so next request fetches fresh data.
    """
    body = await request.body()
    hmac_header = request.headers.get("X-Shopify-Hmac-Sha256", "")

    if not ShopifyClient.verify_webhook(body, hmac_header):
        raise HTTPException(status_code=401, detail="Invalid webhook signature")

    # Extract shop domain from header
    shop_domain = request.headers.get("X-Shopify-Shop-Domain", "")
    if shop_domain:
        await invalidate(f"shopify:{shop_domain}:*")

    return {"status": "ok"}


@router.post("/invalidate-cache/{shop_domain}")
async def invalidate_shopify_cache(shop_domain: str):
    """Manually invalidate Shopify cache for a store."""
    await invalidate(f"shopify:{shop_domain}:*")
    return {"status": "ok"}
