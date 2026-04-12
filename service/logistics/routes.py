from fastapi import APIRouter, HTTPException, Query
from service.logistics.models import (
    LogisticsProvider,
    LogisticsConnectRequest,
    LogisticsInsight,
    ProviderPerformance,
    CityDeliveryMetric,
    PincodeRTOMetric,
)
from service.logistics.providers import get_provider
from service.logistics.analytics import (
    build_logistics_insight,
    compute_provider_performance,
    compute_city_breakdown,
    compute_rto_pincodes,
)
from service.cache import cached, invalidate

router = APIRouter()


@router.post("/connect")
async def connect_logistics(req: LogisticsConnectRequest):
    """Store logistics provider credentials for a brand."""
    # Validate credentials by attempting auth
    try:
        provider = get_provider(
            req.provider,
            api_token=req.api_token,
            email=req.email,
            password=req.password,
            username=req.username,
        )
        await provider.authenticate()
        await provider.close()
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Auth failed for {req.provider.value}: {e}")

    # TODO: store in integrations table (brand_id, platform=provider, credentials)
    return {"status": "ok", "provider": req.provider.value, "brand_id": req.brand_id}


@router.get("/insights/{brand_id}", response_model=LogisticsInsight)
async def get_logistics_insights(
    brand_id: str,
    days: int = Query(30, ge=7, le=90),
    # In production these come from DB; for now pass directly
    provider: LogisticsProvider = Query(...),
    api_token: str | None = Query(None),
    email: str | None = Query(None),
    password: str | None = Query(None),
    username: str | None = Query(None),
):
    """
    Get unified logistics insights across all connected providers.
    Includes: delivery rates, RTO analysis, city breakdown, provider comparison.
    """
    try:
        client = get_provider(provider, api_token=api_token, email=email, password=password, username=username)

        async def fetch():
            await client.authenticate()
            shipments = await client.get_shipments(days)
            insight = build_logistics_insight(shipments)
            return insight.model_dump()

        cache_key = f"logistics:{brand_id}:{provider.value}:{days}"
        data = await cached(cache_key, 3600, fetch)
        return LogisticsInsight(**data)
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Logistics API error: {e}")


@router.get("/provider/{brand_id}/{provider_name}", response_model=ProviderPerformance)
async def get_provider_performance(
    brand_id: str,
    provider_name: str,
    days: int = Query(30, ge=7, le=90),
    api_token: str | None = Query(None),
    email: str | None = Query(None),
    password: str | None = Query(None),
    username: str | None = Query(None),
):
    """Get performance metrics for a single logistics provider."""
    try:
        provider_enum = LogisticsProvider(provider_name)
        client = get_provider(provider_enum, api_token=api_token, email=email, password=password, username=username)
        await client.authenticate()
        shipments = await client.get_shipments(days)
        perf = compute_provider_performance(shipments, provider_enum)
        await client.close()
        return perf
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Provider error: {e}")


@router.get("/cities/{brand_id}", response_model=list[CityDeliveryMetric])
async def get_city_breakdown(
    brand_id: str,
    days: int = Query(30, ge=7, le=90),
    provider: LogisticsProvider = Query(...),
    api_token: str | None = Query(None),
    email: str | None = Query(None),
    password: str | None = Query(None),
    username: str | None = Query(None),
):
    """Get delivery metrics broken down by destination city."""
    try:
        client = get_provider(provider, api_token=api_token, email=email, password=password, username=username)
        await client.authenticate()
        shipments = await client.get_shipments(days)
        cities = compute_city_breakdown(shipments)
        await client.close()
        return cities
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Logistics error: {e}")


@router.get("/rto-pincodes/{brand_id}", response_model=list[PincodeRTOMetric])
async def get_rto_pincodes(
    brand_id: str,
    days: int = Query(30, ge=7, le=90),
    top_n: int = Query(20, ge=5, le=100),
    provider: LogisticsProvider = Query(...),
    api_token: str | None = Query(None),
    email: str | None = Query(None),
    password: str | None = Query(None),
    username: str | None = Query(None),
):
    """Get pincodes with highest RTO rates — critical for blacklisting or COD disabling."""
    try:
        client = get_provider(provider, api_token=api_token, email=email, password=password, username=username)
        await client.authenticate()
        shipments = await client.get_shipments(days)
        pincodes = compute_rto_pincodes(shipments, top_n)
        await client.close()
        return pincodes
    except Exception as e:
        raise HTTPException(status_code=400, detail=f"Logistics error: {e}")


@router.post("/invalidate-cache/{brand_id}")
async def invalidate_logistics_cache(brand_id: str):
    await invalidate(f"logistics:{brand_id}:*")
    return {"status": "ok"}
