"""
Background sync loop — runs every 6 hours.
Refreshes expiring tokens and invalidates cache to force fresh data.
"""

import asyncio
import logging
from datetime import datetime, timedelta, timezone

import httpx

from service.database import SessionLocal
from service.db.crud import get_all_active_integrations, upsert_integration, decrypt_integration
from service.cache import invalidate
from service.meta.client import MetaAdsClient
from service.crypto import decrypt, decrypt_dict

logger = logging.getLogger("strobee.cron")

SYNC_INTERVAL_SECONDS = 6 * 60 * 60  # 6 hours


async def run_sync_loop():
    """Main background loop. Runs token refresh + cache invalidation every 6 hours."""
    logger.info("Background sync loop started")
    while True:
        try:
            await sync_all_brands()
        except Exception as e:
            logger.error(f"Sync cycle failed: {e}", exc_info=True)
        await asyncio.sleep(SYNC_INTERVAL_SECONDS)


async def sync_all_brands():
    """For each active integration: refresh tokens if needed + invalidate cache."""
    async with SessionLocal() as db:
        integrations = await get_all_active_integrations(db)
        logger.info(f"Sync: processing {len(integrations)} active integrations")

        for integration in integrations:
            try:
                await _refresh_if_needed(db, integration)
                # Invalidate cache to force fresh data on next request
                await invalidate(
                    f"{integration.platform}:{str(integration.brand_id)}:*"
                )
            except Exception as e:
                logger.warning(
                    f"Sync failed for {integration.platform} "
                    f"(brand {integration.brand_id}): {e}"
                )


async def _refresh_if_needed(db, integration):
    """Check token_expiry and refresh before it expires."""
    if not integration.token_expiry:
        return  # Permanent token (Shopify, Delhivery, etc.)

    buffer = timedelta(hours=2)
    if integration.token_expiry - buffer > datetime.now(timezone.utc):
        return  # Still valid with buffer

    platform = integration.platform
    brand_id = str(integration.brand_id)

    if platform == "google":
        await _refresh_google(db, brand_id, integration)
    elif platform == "meta":
        await _refresh_meta(db, brand_id, integration)
    elif platform == "shiprocket":
        await _refresh_shiprocket(db, brand_id, integration)

    logger.info(f"Refreshed token for {platform} (brand {brand_id})")


async def _refresh_google(db, brand_id: str, integration):
    """Use refresh_token to get new access_token (1-hour expiry)."""
    d = decrypt_integration(integration)
    if not d["refresh_token"]:
        return

    from service.config import get_settings
    settings = get_settings()

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "grant_type": "refresh_token",
                "refresh_token": d["refresh_token"],
                "client_id": settings.google_client_id,
                "client_secret": settings.google_client_secret,
            },
        )
        resp.raise_for_status()
        data = resp.json()

    await upsert_integration(
        db, brand_id, "google",
        access_token=data["access_token"],
        token_expiry=datetime.now(timezone.utc) + timedelta(seconds=data.get("expires_in", 3600)),
    )


async def _refresh_meta(db, brand_id: str, integration):
    """Exchange current token for new long-lived token (60-day cycle)."""
    d = decrypt_integration(integration)
    if not d["access_token"]:
        return

    try:
        token_resp = await MetaAdsClient.exchange_token(d["access_token"])
        await upsert_integration(
            db, brand_id, "meta",
            access_token=token_resp.access_token,
            token_expiry=datetime.now(timezone.utc) + timedelta(days=60),
        )
    except Exception:
        logger.warning(f"Meta token refresh failed for brand {brand_id} — may need re-auth")


async def _refresh_shiprocket(db, brand_id: str, integration):
    """Re-login with stored email/password (10-day JWT)."""
    d = decrypt_integration(integration)
    md = d["meta_data"]
    email = md.get("email")
    password = md.get("password")
    if not email or not password:
        return

    async with httpx.AsyncClient(timeout=30) as client:
        resp = await client.post(
            "https://apiv2.shiprocket.in/v1/external/auth/login",
            json={"email": email, "password": password},
        )
        resp.raise_for_status()
        new_token = resp.json()["token"]

    await upsert_integration(
        db, brand_id, "shiprocket",
        access_token=new_token,
        token_expiry=datetime.now(timezone.utc) + timedelta(days=10),
    )
