"""
Data aggregator — fetches data from all connected platform services in parallel.
Reads credentials from the integrations DB table (no more query params).
"""

import asyncio
from typing import Optional
from sqlalchemy.ext.asyncio import AsyncSession

from service.chat.models import UnifiedSnapshot
from service.shopify.models import ShopifyInsight
from service.shopify.client import ShopifyClient
from service.meta.models import MetaAccountInsight
from service.meta.client import MetaAdsClient
from service.google.models import GoogleAccountInsight
from service.google.client import GoogleAdsClient
from service.amazon.models import AmazonAccountInsight
from service.amazon.client import AmazonClient
from service.flipkart.models import FlipkartAccountInsight
from service.flipkart.client import FlipkartClient
from service.zepto.models import ZeptoInsight
from service.blinkit.models import BlinkitInsight
from service.logistics.models import LogisticsInsight, LogisticsProvider
from service.logistics.providers import get_provider
from service.logistics.analytics import build_logistics_insight

from service.db.crud import (
    get_active_integrations,
    get_latest_csv_upload,
    get_latest_snapshot,
    get_snapshot_near,
    decrypt_integration,
)
from service.db.models import Integration
from service.cache import cached, get_cache_age_seconds

# All platform caches use this TTL in aggregator — keep in sync with the
# cached(..., 3600, ...) calls below. get_cache_age_seconds uses this to
# derive age from remaining TTL.
_PLATFORM_CACHE_TTL = 3600


async def fetch_unified_snapshot(
    brand_id: str,
    days: int,
    db: AsyncSession,
) -> UnifiedSnapshot:
    """
    Fetch data from all connected platforms in parallel.
    Reads credentials from DB — only fetches platforms the brand has connected.
    """
    # 1. Load all active integrations for this brand
    integrations = await get_active_integrations(db, brand_id)
    creds = {i.platform: i for i in integrations}

    # 2. Build async tasks for connected platforms only
    # Decrypt credentials before passing to clients
    tasks: dict[str, asyncio.Task] = {}

    if "shopify" in creds:
        i = creds["shopify"]
        d = decrypt_integration(i)
        tasks["shopify"] = _fetch_shopify(brand_id, i.shop_domain, d["access_token"], days)

    if "meta" in creds:
        i = creds["meta"]
        d = decrypt_integration(i)
        tasks["meta"] = _fetch_meta(brand_id, d["access_token"], i.account_id, days)

    if "google" in creds:
        i = creds["google"]
        d = decrypt_integration(i)
        tasks["google"] = _fetch_google(brand_id, d["access_token"], d["refresh_token"], i.account_id, days)

    if "amazon" in creds:
        i = creds["amazon"]
        d = decrypt_integration(i)
        md = d["meta_data"]
        tasks["amazon"] = _fetch_amazon(
            brand_id, d["refresh_token"], md.get("seller_id", i.account_id),
            md.get("marketplace_id", "A21TJRUUN4KGV"), days,
        )

    if "flipkart" in creds:
        i = creds["flipkart"]
        d = decrypt_integration(i)
        tasks["flipkart"] = _fetch_flipkart(
            brand_id, d["access_token"], d["refresh_token"], days,
        )

    # Logistics — check all logistics providers
    for platform in ("shiprocket", "delhivery", "xpressbees", "bluedart", "ecom_express", "dtdc", "shadowfax"):
        if platform in creds:
            i = creds[platform]
            d = decrypt_integration(i)
            md = d["meta_data"]
            tasks["logistics"] = _fetch_logistics(
                brand_id, platform, d["access_token"],
                md.get("email"), md.get("password"), days,
            )
            break  # Use first connected logistics provider

    # 3. Run all in parallel
    if tasks:
        results = await asyncio.gather(*tasks.values(), return_exceptions=True)
        platform_data = {}
        for key, result in zip(tasks.keys(), results):
            if isinstance(result, Exception):
                platform_data[key] = None
            else:
                platform_data[key] = result
    else:
        platform_data = {}

    # 3b. Fallback to stored snapshots for any platform that failed or returned None
    SNAPSHOT_MODEL_MAP = {
        "shopify": ShopifyInsight,
        "meta": MetaAccountInsight,
        "google": GoogleAccountInsight,
        "amazon": AmazonAccountInsight,
        "flipkart": FlipkartAccountInsight,
        "logistics": LogisticsInsight,
    }
    for platform_key in list(creds.keys()):
        # Map logistics provider names to "logistics" key
        snap_key = platform_key
        if platform_key in ("shiprocket", "delhivery", "xpressbees", "bluedart", "ecom_express", "dtdc", "shadowfax"):
            snap_key = "logistics"

        if platform_data.get(snap_key) is None and snap_key in SNAPSHOT_MODEL_MAP:
            snapshot_row = await get_latest_snapshot(db, brand_id, snap_key)
            if snapshot_row:
                try:
                    model_cls = SNAPSHOT_MODEL_MAP[snap_key]
                    platform_data[snap_key] = model_cls(**snapshot_row.data)
                except Exception:
                    pass

    # 4. Load latest CSV uploads for q-commerce
    zepto_snapshot = None
    blinkit_snapshot = None

    zepto_csv = await get_latest_csv_upload(db, brand_id, "zepto")
    if zepto_csv:
        try:
            zepto_snapshot = ZeptoInsight(**zepto_csv.parsed_data)
        except Exception:
            pass

    blinkit_csv = await get_latest_csv_upload(db, brand_id, "blinkit")
    if blinkit_csv:
        try:
            blinkit_snapshot = BlinkitInsight(**blinkit_csv.parsed_data)
        except Exception:
            pass

    # ─ Per-platform data freshness (Batch 8) ─────────────────────────────
    # Cache keys use the pattern "{platform}:{brand_id}:{days}". Check age for
    # each active platform so the prompt can caveat stale answers. None means
    # we don't know (no cached entry — likely just fetched live, or logistics
    # which doesn't go through the Redis cache).
    data_age: dict[str, Optional[int]] = {}
    for platform_key, pdata in platform_data.items():
        if pdata is None:
            continue
        if platform_key == "logistics":
            # Logistics is fetched on-demand without caching in aggregator; skip.
            continue
        cache_key = f"{platform_key}:{brand_id}:{days}"
        try:
            data_age[platform_key] = await get_cache_age_seconds(cache_key, _PLATFORM_CACHE_TTL)
        except Exception:
            data_age[platform_key] = None

    return UnifiedSnapshot(
        shopify=platform_data.get("shopify"),
        meta=platform_data.get("meta"),
        google=platform_data.get("google"),
        amazon=platform_data.get("amazon"),
        flipkart=platform_data.get("flipkart"),
        zepto=zepto_snapshot,
        blinkit=blinkit_snapshot,
        logistics=platform_data.get("logistics"),
        data_age_seconds=data_age,
    )


_SNAPSHOT_MODEL_MAP = {
    "shopify": ShopifyInsight,
    "meta": MetaAccountInsight,
    "google": GoogleAccountInsight,
    "amazon": AmazonAccountInsight,
    "flipkart": FlipkartAccountInsight,
    "logistics": LogisticsInsight,
}


async def load_prev_unified_snapshot(
    brand_id: str,
    db: AsyncSession,
    days_ago: int = 7,
) -> Optional[UnifiedSnapshot]:
    """
    Build a UnifiedSnapshot from stored snapshots closest to `days_ago`.
    Used by Batch 6A to establish a WoW baseline for fatigue / trend alerts.

    Returns None if no platform has a usable prior snapshot — the caller
    should pass None through to generate_alerts, which then skips trend alerts
    rather than fire on noise.
    """
    platform_data: dict[str, object] = {}

    for platform, model_cls in _SNAPSHOT_MODEL_MAP.items():
        row = await get_snapshot_near(db, brand_id, platform, target_days_ago=days_ago)
        if row is None:
            continue
        try:
            platform_data[platform] = model_cls(**row.data)
        except Exception:
            # Schema drift between old stored rows and current models — ignore;
            # caller gets a partial prev snapshot, fatigue alerts degrade gracefully.
            continue

    if not platform_data:
        return None

    return UnifiedSnapshot(
        shopify=platform_data.get("shopify"),
        meta=platform_data.get("meta"),
        google=platform_data.get("google"),
        amazon=platform_data.get("amazon"),
        flipkart=platform_data.get("flipkart"),
        logistics=platform_data.get("logistics"),
    )


# ─── Individual Platform Fetchers ────────────────────────────────────────────
# Cache keys now use brand_id for isolation.


async def _fetch_shopify(
    brand_id: str, domain: Optional[str], token: Optional[str], days: int
) -> Optional[ShopifyInsight]:
    if not domain or not token:
        return None
    client = ShopifyClient(domain, token)
    try:
        async def fetch():
            result = await client.get_full_insight(days)
            return result.model_dump()
        data = await cached(f"shopify:{brand_id}:{days}", 3600, fetch)
        return ShopifyInsight(**data)
    finally:
        await client.close()


async def _fetch_meta(
    brand_id: str, token: Optional[str], account_id: Optional[str], days: int
) -> Optional[MetaAccountInsight]:
    if not token or not account_id:
        return None
    client = MetaAdsClient(token)
    try:
        async def fetch():
            result = await client.get_account_insights(account_id, days)
            return result.model_dump()
        data = await cached(f"meta:{brand_id}:{days}", 3600, fetch)
        return MetaAccountInsight(**data)
    finally:
        await client.close()


async def _fetch_google(
    brand_id: str, token: Optional[str], refresh_token: Optional[str],
    customer_id: Optional[str], days: int
) -> Optional[GoogleAccountInsight]:
    if not refresh_token or not customer_id:
        return None
    client = GoogleAdsClient(refresh_token, customer_id)
    async def fetch():
        result = client.get_account_insights(days)
        return result.model_dump()
    data = await cached(f"google:{brand_id}:{days}", 3600, fetch)
    return GoogleAccountInsight(**data)


async def _fetch_amazon(
    brand_id: str, refresh_token: Optional[str], seller_id: Optional[str],
    marketplace_id: str, days: int
) -> Optional[AmazonAccountInsight]:
    if not refresh_token or not seller_id:
        return None
    client = AmazonClient(refresh_token, seller_id, marketplace_id)
    try:
        async def fetch():
            result = await client.get_account_insights(days)
            return result.model_dump()
        data = await cached(f"amazon:{brand_id}:{days}", 3600, fetch)
        return AmazonAccountInsight(**data)
    finally:
        await client.close()


async def _fetch_flipkart(
    brand_id: str, client_id: Optional[str], client_secret: Optional[str], days: int
) -> Optional[FlipkartAccountInsight]:
    if not client_id or not client_secret:
        return None
    client = FlipkartClient(client_id, client_secret)
    try:
        async def fetch():
            result = await client.get_account_insights(days)
            return result.model_dump()
        data = await cached(f"flipkart:{brand_id}:{days}", 3600, fetch)
        return FlipkartAccountInsight(**data)
    finally:
        await client.close()


async def _fetch_logistics(
    brand_id: str, provider_name: str, api_token: Optional[str],
    email: Optional[str], password: Optional[str], days: int
) -> Optional[LogisticsInsight]:
    try:
        provider_enum = LogisticsProvider(provider_name)
    except ValueError:
        return None
    client = get_provider(provider_enum, api_token=api_token, email=email, password=password)
    try:
        await client.authenticate()
        shipments = await client.get_shipments(days)
        return build_logistics_insight(shipments)
    finally:
        await client.close()
