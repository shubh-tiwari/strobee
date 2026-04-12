"""
Mock seed endpoint — creates 3 test brands with full mock data.
Hit POST /api/mock/seed to populate the database.
"""

from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession

from service.database import get_db
from service.db.crud import (
    get_brand_by_email,
    create_brand,
    upsert_integration,
    save_csv_upload,
)
from service.db.models import Snapshot
from service.auth.utils import hash_password
from service.mock.data import (
    BRANDS,
    # Brand 1: GlowBite
    GLOWBITE_META, GLOWBITE_BLINKIT, GLOWBITE_ZEPTO, GLOWBITE_LOGISTICS,
    # Brand 2: Aura
    AURA_SHOPIFY, AURA_AMAZON, AURA_FLIPKART, AURA_LOGISTICS,
    # Brand 3: UrbanThread
    URBAN_SHOPIFY, URBAN_META, URBAN_GOOGLE, URBAN_LOGISTICS,
)

router = APIRouter()


@router.post("/seed")
async def seed_mock_data(db: AsyncSession = Depends(get_db)):
    """
    Create 3 mock brands with full snapshot data.

    Brand 1: GlowBite Snacks — Meta + Blinkit + Zepto + Shiprocket
    Brand 2: Aura Skincare — Shopify + Amazon + Flipkart + Delhivery + Xpressbees
    Brand 3: UrbanThread — Shopify + Meta + Google + Delhivery + Shiprocket

    Login credentials:
      founder@glowbite.in / glowbite123
      ceo@auraskin.in / aura123
      hello@urbanthread.in / urban123
    """
    results = []

    for brand_info in BRANDS:
        existing = await get_brand_by_email(db, brand_info["email"])
        if existing:
            results.append({"brand": brand_info["name"], "status": "already exists", "email": brand_info["email"]})
            continue

        brand = await create_brand(
            db, brand_info["name"], brand_info["email"],
            hash_password(brand_info["password"]),
        )
        bid = str(brand.id)

        if brand_info["email"] == "founder@glowbite.in":
            await _seed_glowbite(db, bid)
        elif brand_info["email"] == "ceo@auraskin.in":
            await _seed_aura(db, bid)
        elif brand_info["email"] == "hello@urbanthread.in":
            await _seed_urban(db, bid)

        results.append({
            "brand": brand_info["name"],
            "status": "created",
            "email": brand_info["email"],
            "password": brand_info["password"],
            "brand_id": bid,
        })

    return {"seeded": results}


async def _seed_glowbite(db: AsyncSession, brand_id: str):
    """GlowBite: Meta Ads + Blinkit + Zepto + Shiprocket"""
    # Integrations (mock tokens)
    await upsert_integration(db, brand_id, "meta",
        access_token="mock_meta_token_glowbite",
        account_id="act_glowbite_123",
    )
    await upsert_integration(db, brand_id, "blinkit",
        meta_data={"type": "csv_upload"},
    )
    await upsert_integration(db, brand_id, "zepto",
        meta_data={"type": "csv_upload"},
    )
    await upsert_integration(db, brand_id, "shiprocket",
        access_token="mock_shiprocket_jwt",
        meta_data={"email": "ops@glowbite.in", "password": "mock"},
    )

    # Snapshots (platform data stored as JSONB)
    await _save_snapshot(db, brand_id, "meta", GLOWBITE_META)
    await _save_snapshot(db, brand_id, "logistics", GLOWBITE_LOGISTICS)

    # CSV uploads for q-commerce
    await save_csv_upload(db, brand_id, "blinkit", "blinkit_march_2026.csv", GLOWBITE_BLINKIT)
    await save_csv_upload(db, brand_id, "zepto", "zepto_march_2026.csv", GLOWBITE_ZEPTO)


async def _seed_aura(db: AsyncSession, brand_id: str):
    """Aura: Shopify + Amazon + Flipkart + Delhivery + Xpressbees"""
    await upsert_integration(db, brand_id, "shopify",
        access_token="mock_shopify_token_aura",
        shop_domain="auraskin.myshopify.com",
    )
    await upsert_integration(db, brand_id, "amazon",
        refresh_token="mock_amazon_refresh_aura",
        account_id="AURA-IN-SELLER",
        meta_data={"seller_id": "AURA-IN-SELLER", "marketplace_id": "A21TJRUUN4KGV"},
    )
    await upsert_integration(db, brand_id, "flipkart",
        access_token="mock_fk_client_id",
        refresh_token="mock_fk_client_secret",
        meta_data={"client_id": "mock_fk_client_id"},
    )
    await upsert_integration(db, brand_id, "delhivery",
        access_token="mock_delhivery_token_aura",
    )
    await upsert_integration(db, brand_id, "xpressbees",
        access_token="mock_xpressbees_token_aura",
    )

    await _save_snapshot(db, brand_id, "shopify", AURA_SHOPIFY)
    await _save_snapshot(db, brand_id, "amazon", AURA_AMAZON)
    await _save_snapshot(db, brand_id, "flipkart", AURA_FLIPKART)
    await _save_snapshot(db, brand_id, "logistics", AURA_LOGISTICS)


async def _seed_urban(db: AsyncSession, brand_id: str):
    """UrbanThread: Shopify + Meta + Google + Delhivery + Shiprocket"""
    await upsert_integration(db, brand_id, "shopify",
        access_token="mock_shopify_token_urban",
        shop_domain="urbanthread.myshopify.com",
    )
    await upsert_integration(db, brand_id, "meta",
        access_token="mock_meta_token_urban",
        account_id="act_urban_456",
    )
    await upsert_integration(db, brand_id, "google",
        access_token="mock_google_token_urban",
        refresh_token="mock_google_refresh_urban",
        account_id="123-456-7890",
    )
    await upsert_integration(db, brand_id, "delhivery",
        access_token="mock_delhivery_token_urban",
    )
    await upsert_integration(db, brand_id, "shiprocket",
        access_token="mock_shiprocket_jwt_urban",
        meta_data={"email": "ops@urbanthread.in", "password": "mock"},
    )

    await _save_snapshot(db, brand_id, "shopify", URBAN_SHOPIFY)
    await _save_snapshot(db, brand_id, "meta", URBAN_META)
    await _save_snapshot(db, brand_id, "google", URBAN_GOOGLE)
    await _save_snapshot(db, brand_id, "logistics", URBAN_LOGISTICS)


async def _save_snapshot(db: AsyncSession, brand_id: str, platform: str, data: dict):
    import uuid
    snapshot = Snapshot(brand_id=uuid.UUID(brand_id), platform=platform, data=data)
    db.add(snapshot)
    await db.commit()
