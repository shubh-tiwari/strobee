"""
Pre-compute insights cron — runs every 6 hours.
Fetches snapshot, computes metrics, generates alerts for all brands,
then caches the result in Redis so chat can serve from cache.
"""

import asyncio
import json
import logging

from service.database import SessionLocal
from service.db.crud import get_all_brands
from service.cache import get_redis
from service.chat.aggregator import fetch_unified_snapshot
from service.chat.metrics import compute_derived_metrics
from service.chat.recommendations import generate_alerts

logger = logging.getLogger("strobee.cron.insights")

INSIGHTS_INTERVAL_SECONDS = 6 * 60 * 60  # 6 hours


async def run_insights_loop():
    """Pre-compute snapshot+metrics+alerts for all brands and cache in Redis."""
    logger.info("Insights pre-compute loop started")
    await asyncio.sleep(120)  # Wait 2 min after startup for sync to finish first
    while True:
        try:
            await precompute_all_brands()
        except Exception as e:
            logger.error(f"Insights precompute failed: {e}", exc_info=True)
        await asyncio.sleep(INSIGHTS_INTERVAL_SECONDS)


async def precompute_all_brands():
    """For each brand, compute insights and cache in Redis."""
    async with SessionLocal() as db:
        brands = await get_all_brands(db)
        logger.info(f"Pre-computing insights for {len(brands)} brands")

        for brand in brands:
            brand_id = str(brand.id)
            try:
                snapshot = await fetch_unified_snapshot(brand_id, 30, db)
                metrics = compute_derived_metrics(snapshot)
                alerts = generate_alerts(snapshot, metrics, brand=brand)

                cache_data = {
                    "snapshot": snapshot.model_dump(),
                    "metrics": metrics.model_dump(),
                    "alerts": [a.model_dump() for a in alerts],
                }

                r = await get_redis()
                await r.set(
                    f"precomputed:{brand_id}",
                    json.dumps(cache_data, default=str),
                    ex=7 * 3600,  # 7 hours TTL (slightly longer than refresh interval)
                )
                logger.info(f"Pre-computed insights for brand {brand_id}")
            except Exception as e:
                logger.warning(f"Precompute failed for brand {brand_id}: {e}")

            await asyncio.sleep(2)  # Avoid thundering herd
