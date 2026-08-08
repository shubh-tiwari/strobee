"""
Pre-compute insights cron — runs every 6 hours.
Fetches snapshot, computes metrics, generates alerts for all brands,
then caches the result in Redis so chat can serve from cache.
"""

import asyncio
import json
import logging

from service.database import SessionLocal
from service.db.crud import get_all_brands, save_snapshot
from service.cache import get_redis
from service.chat.aggregator import fetch_unified_snapshot, load_prev_unified_snapshot
from service.chat.metrics import compute_derived_metrics
from service.chat.recommendations import generate_alerts
from service.plans import resolve_plan
from service.agents.chief_of_staff import run_standup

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

                # 6A: persist per-platform snapshots so next week's cron can
                # compute WoW deltas (fatigue detection, trend-based alerts).
                # One row per platform per cron run — ~4/day, retention handled
                # externally (TODO: cleanup job when volume grows).
                await _persist_platform_snapshots(db, brand_id, snapshot)

                # 6A: load ~7d-ago snapshot for WoW trend detection. None on new brands.
                prev_snapshot = await load_prev_unified_snapshot(brand_id, db, days_ago=7)

                metrics = compute_derived_metrics(snapshot, brand=brand)
                alerts = generate_alerts(
                    snapshot, metrics, brand=brand, prev_snapshot=prev_snapshot
                )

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

                # Chief-of-Staff standup — paying brands only (makes an Opus call
                # via the Attribution Analyst). Isolated in its own try so a synth
                # failure never affects the precompute already cached above.
                if resolve_plan(brand.plan) in ("pro", "trial"):
                    try:
                        standup = await run_standup(db, brand, snapshot, metrics, alerts)
                        logger.info(
                            f"Standup for brand {brand_id}: {standup.open_task_count} open, "
                            f"{standup.critical_count} critical"
                        )
                    except Exception as e:
                        logger.warning(f"Standup failed for brand {brand_id}: {e}")
            except Exception as e:
                logger.warning(f"Precompute failed for brand {brand_id}: {e}")

            await asyncio.sleep(2)  # Avoid thundering herd


async def _persist_platform_snapshots(db, brand_id: str, snapshot) -> None:
    """Store per-platform snapshots in the `snapshots` table for WoW history."""
    mapping = {
        "shopify": snapshot.shopify,
        "meta": snapshot.meta,
        "google": snapshot.google,
        "amazon": snapshot.amazon,
        "flipkart": snapshot.flipkart,
        "logistics": snapshot.logistics,
    }
    for platform, data in mapping.items():
        if data is None:
            continue
        try:
            await save_snapshot(db, brand_id, platform, data.model_dump())
        except Exception as e:
            logger.warning(f"save_snapshot failed for {platform} brand {brand_id}: {e}")
