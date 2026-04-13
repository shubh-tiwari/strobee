"""
Unified endpoint — single payload with all platform data, metrics, alerts, and integration status.
"""

from datetime import datetime, timezone
from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from service.database import get_db
from service.auth.deps import get_current_brand
from service.db.crud import get_active_integrations, get_brand_by_id
from service.chat.aggregator import fetch_unified_snapshot, load_prev_unified_snapshot
from service.chat.metrics import compute_derived_metrics
from service.chat.recommendations import generate_alerts

router = APIRouter()


def _compute_status(integration) -> str:
    if not integration.is_active:
        return "disconnected"
    if integration.token_expiry and integration.token_expiry < datetime.now(timezone.utc):
        return "expired"
    return "connected"


@router.get("/")
async def get_unified(
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
    days: int = Query(30, ge=7, le=90),
):
    """
    Single endpoint that returns everything:
    - Raw platform data (only connected platforms)
    - Cross-channel derived metrics
    - Smart alerts/recommendations
    - Integration connection status
    """
    brand = await get_brand_by_id(db, brand_id)
    snapshot = await fetch_unified_snapshot(brand_id, days, db)
    prev_snapshot = await load_prev_unified_snapshot(brand_id, db, days_ago=7)
    metrics = compute_derived_metrics(snapshot, brand=brand)
    alerts = generate_alerts(snapshot, metrics, brand=brand, prev_snapshot=prev_snapshot)

    integrations = await get_active_integrations(db, brand_id)

    return {
        "brand_id": brand_id,
        "period_days": days,
        "snapshot": snapshot.model_dump(),
        "metrics": metrics.model_dump(),
        "alerts": [a.model_dump() for a in alerts],
        "integrations": [
            {
                "platform": i.platform,
                "status": _compute_status(i),
                "account_id": i.account_id,
                "shop_domain": i.shop_domain,
                "connected_at": i.connected_at.isoformat() if i.connected_at else None,
            }
            for i in integrations
        ],
    }
