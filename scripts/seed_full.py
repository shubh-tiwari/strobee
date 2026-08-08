"""
Seed ONE fully-loaded demo brand — every platform connected + rich snapshots +
q-commerce CSVs + a run of the team standup — so the whole app visualizes end to end.

Run:  poetry run python scripts/seed_full.py

Login: demo@pulsenaturals.in / pulse123  (Pro plan)
"""

import asyncio
import uuid

from service.database import SessionLocal
from service.db.crud import get_brand_by_email, create_brand, upsert_integration, save_csv_upload
from service.db.models import Snapshot
from service.auth.utils import hash_password
from service.mock.data import (
    AURA_SHOPIFY, AURA_AMAZON, AURA_FLIPKART,   # richest Shopify (SKUs/cities/weekly/customers) + marketplaces
    URBAN_META, URBAN_GOOGLE, URBAN_LOGISTICS,  # ad accounts + logistics
    GLOWBITE_BLINKIT, GLOWBITE_ZEPTO,           # q-commerce CSV data
)
from service.chat.aggregator import fetch_unified_snapshot
from service.chat.metrics import compute_derived_metrics
from service.chat.recommendations import generate_alerts
from service.agents.chief_of_staff import run_standup

EMAIL = "demo@pulsenaturals.in"
PASSWORD = "pulse123"
NAME = "Pulse Naturals"


async def main() -> None:
    async with SessionLocal() as db:
        brand = await get_brand_by_email(db, EMAIL)
        if brand:
            print(f"Brand exists — refreshing data ({brand.id})")
        else:
            brand = await create_brand(db, NAME, EMAIL, hash_password(PASSWORD))
            print(f"Created brand {brand.id}")
        bid = str(brand.id)

        # Pro + full segmentation → unlocks contribution ROAS, brand context, no profile nag.
        brand.plan = "pro"
        brand.category = "skincare"
        brand.gross_margin_pct = 55
        brand.primary_market_tier = "mixed"
        await db.commit()

        # Every platform connected (mock creds; the aggregator falls back to the
        # stored snapshot rows below when the live fetch fails).
        await upsert_integration(db, bid, "shopify", access_token="mock_shopify", shop_domain="pulsenaturals.myshopify.com")
        await upsert_integration(db, bid, "meta", access_token="mock_meta", account_id="act_pulse_001")
        await upsert_integration(db, bid, "google", access_token="mock_g", refresh_token="mock_gr", account_id="123-456-7890")
        await upsert_integration(db, bid, "amazon", refresh_token="mock_amz", account_id="PULSE-IN-SELLER", meta_data={"seller_id": "PULSE-IN-SELLER", "marketplace_id": "A21TJRUUN4KGV"})
        await upsert_integration(db, bid, "flipkart", access_token="mock_fk", meta_data={"client_id": "mock_fk"})
        await upsert_integration(db, bid, "shiprocket", access_token="mock_sr", meta_data={"email": "ops@pulsenaturals.in", "password": "mock"})
        await upsert_integration(db, bid, "blinkit", meta_data={"type": "csv_upload"})
        await upsert_integration(db, bid, "zepto", meta_data={"type": "csv_upload"})

        # Snapshot rows (JSONB) — what the dashboard + agents read.
        for platform, data in [
            ("shopify", AURA_SHOPIFY),
            ("meta", URBAN_META),
            ("google", URBAN_GOOGLE),
            ("amazon", AURA_AMAZON),
            ("flipkart", AURA_FLIPKART),
            ("logistics", URBAN_LOGISTICS),
        ]:
            db.add(Snapshot(brand_id=uuid.UUID(bid), platform=platform, data=data))
        await db.commit()

        # Q-commerce comes from CSV uploads, not snapshots.
        await save_csv_upload(db, bid, "blinkit", "blinkit_seed.csv", GLOWBITE_BLINKIT)
        await save_csv_upload(db, bid, "zepto", "zepto_seed.csv", GLOWBITE_ZEPTO)

        print("Integrations + snapshots + CSVs seeded. Running the team standup…")

        # Populate the Standup + Team tracker + tasks by actually running the team.
        try:
            snapshot = await fetch_unified_snapshot(bid, 30, db)
            metrics = compute_derived_metrics(snapshot, brand=brand)
            alerts = generate_alerts(snapshot, metrics, brand=brand)
            standup = await run_standup(db, brand, snapshot, metrics, alerts)
            print(f"Standup ran: {standup.open_task_count} open · {standup.critical_count} critical · {standup.pending_approvals} awaiting approval")
        except Exception as e:
            print(f"Standup step skipped ({type(e).__name__}: {e}). Data is seeded — click 'Run standup' in the app.")

        print("\n=== DONE ===")
        print(f"Login: {EMAIL} / {PASSWORD}  (Pro)")
        print(f"brand_id: {bid}")


if __name__ == "__main__":
    asyncio.run(main())
