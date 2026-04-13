"""
Integration management — brands choose which platforms to connect.
Handles OAuth initiation, credential storage, and disconnect.
"""

from datetime import datetime, timedelta, timezone
from typing import Optional
from fastapi import APIRouter, HTTPException, Depends, Query
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from service.database import get_db
from service.auth.deps import get_current_brand
from service.db.crud import (
    get_active_integrations,
    get_integration,
    upsert_integration,
    deactivate_integration,
)
from service.config import get_settings
from service.reports.trigger import maybe_fire_welcome_report
from service.shopify.client import ShopifyClient
from service.meta.client import MetaAdsClient

router = APIRouter()


# ─── Supported Platforms ─────────────────────────────────────────────────────

OAUTH_PLATFORMS = {"shopify", "meta", "google"}
API_KEY_PLATFORMS = {"delhivery", "xpressbees", "bluedart", "ecom_express", "dtdc", "shadowfax"}
CREDENTIAL_PLATFORMS = {"amazon", "flipkart", "shiprocket"}
CSV_PLATFORMS = {"zepto", "blinkit", "instamart"}

ALL_PLATFORMS = OAUTH_PLATFORMS | API_KEY_PLATFORMS | CREDENTIAL_PLATFORMS | CSV_PLATFORMS


# ─── Request Schemas ─────────────────────────────────────────────────────────


class ConnectOAuthRequest(BaseModel):
    """For Shopify/Meta/Google — initiate OAuth flow."""
    redirect_uri: Optional[str] = None
    shop_domain: Optional[str] = None  # Shopify only


class ConnectCredentialRequest(BaseModel):
    """For all platform connection types."""
    redirect_uri: Optional[str] = None
    access_token: Optional[str] = None
    refresh_token: Optional[str] = None
    api_key: Optional[str] = None
    account_id: Optional[str] = None
    shop_domain: Optional[str] = None
    email: Optional[str] = None
    password: Optional[str] = None
    client_id: Optional[str] = None
    client_secret: Optional[str] = None
    seller_id: Optional[str] = None
    marketplace_id: Optional[str] = None
    meta_data: Optional[dict] = None


# ─── Helpers ─────────────────────────────────────────────────────────────────


def _compute_status(integration) -> str:
    if not integration.is_active:
        return "disconnected"
    if integration.token_expiry and integration.token_expiry < datetime.now(timezone.utc):
        return "expired"
    return "connected"


# ─── List Integrations ───────────────────────────────────────────────────────


@router.get("/")
async def list_integrations(
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """List all integrations for the current brand with connection status."""
    integrations = await get_active_integrations(db, brand_id)

    connected = [
        {
            "platform": i.platform,
            "status": _compute_status(i),
            "account_id": i.account_id,
            "shop_domain": i.shop_domain,
            "connected_at": i.connected_at.isoformat() if i.connected_at else None,
            "token_expiry": i.token_expiry.isoformat() if i.token_expiry else None,
        }
        for i in integrations
    ]

    # Also return available (unconnected) platforms
    connected_platforms = {i.platform for i in integrations}
    available = [
        {"platform": p, "type": _platform_type(p)}
        for p in sorted(ALL_PLATFORMS)
        if p not in connected_platforms
    ]

    return {"connected": connected, "available": available}


def _platform_type(platform: str) -> str:
    if platform in OAUTH_PLATFORMS:
        return "oauth"
    if platform in API_KEY_PLATFORMS:
        return "api_key"
    if platform in CSV_PLATFORMS:
        return "csv_upload"
    return "credentials"


# ─── Connect Platform ────────────────────────────────────────────────────────


@router.post("/{platform}/connect")
async def connect_platform(
    platform: str,
    req: ConnectCredentialRequest,
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """
    Connect a platform. Behavior depends on platform type:
    - OAuth (shopify/meta/google): returns auth URL to redirect user to
    - API key (delhivery/xpressbees/etc): stores key directly
    - Credentials (amazon/flipkart/shiprocket): stores credentials
    """
    if platform not in ALL_PLATFORMS:
        raise HTTPException(status_code=400, detail=f"Unknown platform: {platform}")

    settings = get_settings()

    # ── OAuth platforms: return auth URL ──────────────────────────────
    if platform == "shopify":
        if not req.shop_domain:
            raise HTTPException(status_code=400, detail="shop_domain required for Shopify")
        redirect_uri = req.redirect_uri or f"{settings.app_url}/api/shopify/auth/callback"
        install_url = ShopifyClient.get_install_url(req.shop_domain, redirect_uri)
        # Store shop_domain early so callback can find the brand
        await upsert_integration(
            db, brand_id, "shopify", shop_domain=req.shop_domain,
            meta_data={"pending_oauth": True},
        )
        return {"type": "oauth", "auth_url": install_url, "platform": platform}

    if platform == "meta":
        redirect_uri = req.redirect_uri or f"{settings.app_url}/api/meta/auth/callback"
        # If user already has a short-lived token, exchange it
        if req.access_token:
            token_resp = await MetaAdsClient.exchange_token(req.access_token)
            await upsert_integration(
                db, brand_id, "meta",
                access_token=token_resp.access_token,
                account_id=req.account_id,
                token_expiry=datetime.now(timezone.utc) + timedelta(days=60),
            )
            await maybe_fire_welcome_report(db, brand_id)
            return {"type": "connected", "platform": platform, "expires_in_days": 60}
        # Otherwise return OAuth URL
        auth_url = (
            f"https://www.facebook.com/v21.0/dialog/oauth"
            f"?client_id={settings.meta_app_id}"
            f"&redirect_uri={redirect_uri}"
            f"&state={brand_id}"
            f"&scope=ads_management,ads_read"
        )
        return {"type": "oauth", "auth_url": auth_url, "platform": platform}

    if platform == "google":
        redirect_uri = req.redirect_uri or f"{settings.app_url}/api/google/auth/callback"
        auth_url = (
            f"https://accounts.google.com/o/oauth2/v2/auth"
            f"?client_id={settings.google_client_id}"
            f"&redirect_uri={redirect_uri}"
            f"&response_type=code"
            f"&scope=https://www.googleapis.com/auth/adwords"
            f"&access_type=offline"
            f"&prompt=consent"
            f"&state={brand_id}"
        )
        return {"type": "oauth", "auth_url": auth_url, "platform": platform}

    # ── API key platforms ─────────────────────────────────────────────
    if platform in API_KEY_PLATFORMS:
        if not req.api_key:
            raise HTTPException(status_code=400, detail=f"api_key required for {platform}")
        await upsert_integration(
            db, brand_id, platform,
            access_token=req.api_key,
            meta_data=req.meta_data,
        )
        await maybe_fire_welcome_report(db, brand_id)
        return {"type": "connected", "platform": platform}

    # ── Shiprocket (email + password → JWT) ──────────────────────────
    if platform == "shiprocket":
        if not req.email or not req.password:
            raise HTTPException(status_code=400, detail="email and password required for Shiprocket")
        # Authenticate to get JWT
        import httpx
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                "https://apiv2.shiprocket.in/v1/external/auth/login",
                json={"email": req.email, "password": req.password},
            )
            if resp.status_code != 200:
                raise HTTPException(status_code=400, detail="Shiprocket auth failed")
            sr_token = resp.json()["token"]

        await upsert_integration(
            db, brand_id, "shiprocket",
            access_token=sr_token,
            token_expiry=datetime.now(timezone.utc) + timedelta(days=10),
            meta_data={"email": req.email, "password": req.password},
        )
        await maybe_fire_welcome_report(db, brand_id)
        return {"type": "connected", "platform": platform, "expires_in_days": 10}

    # ── Amazon ───────────────────────────────────────────────────────
    if platform == "amazon":
        if not req.refresh_token or not req.seller_id:
            raise HTTPException(status_code=400, detail="refresh_token and seller_id required for Amazon")
        await upsert_integration(
            db, brand_id, "amazon",
            refresh_token=req.refresh_token,
            account_id=req.seller_id,
            meta_data={
                "marketplace_id": req.marketplace_id or "A21TJRUUN4KGV",
                "seller_id": req.seller_id,
            },
        )
        await maybe_fire_welcome_report(db, brand_id)
        return {"type": "connected", "platform": platform}

    # ── Flipkart ─────────────────────────────────────────────────────
    if platform == "flipkart":
        if not req.client_id or not req.client_secret:
            raise HTTPException(status_code=400, detail="client_id and client_secret required for Flipkart")
        await upsert_integration(
            db, brand_id, "flipkart",
            access_token=req.client_id,
            refresh_token=req.client_secret,
            meta_data={"client_id": req.client_id},
        )
        await maybe_fire_welcome_report(db, brand_id)
        return {"type": "connected", "platform": platform}

    # ── CSV platforms (just mark as enabled) ──────────────────────────
    if platform in CSV_PLATFORMS:
        await upsert_integration(
            db, brand_id, platform,
            meta_data={"type": "csv_upload"},
        )
        await maybe_fire_welcome_report(db, brand_id)
        return {"type": "connected", "platform": platform, "note": "Upload CSVs via /api/{platform}/upload/sales"}

    raise HTTPException(status_code=400, detail=f"Unsupported platform: {platform}")


# ─── Disconnect Platform ─────────────────────────────────────────────────────


@router.delete("/{platform}")
async def disconnect_platform(
    platform: str,
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """Disconnect a platform (soft delete — can reconnect later)."""
    deleted = await deactivate_integration(db, brand_id, platform)
    if not deleted:
        raise HTTPException(status_code=404, detail=f"No active integration for {platform}")
    return {"status": "disconnected", "platform": platform}
