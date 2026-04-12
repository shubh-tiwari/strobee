"""
Billing / plan management routes.
"""

from datetime import date, datetime, timedelta, timezone

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy.ext.asyncio import AsyncSession

from service.database import get_db
from service.auth.deps import get_current_brand
from service.db.crud import get_brand_by_id
from service.plans import PLAN_LIMITS, TRIAL_DAYS

router = APIRouter()


class UpdatePlanRequest(BaseModel):
    plan: str


@router.get("/plan")
async def get_plan(
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """Get current plan info and usage."""
    brand = await get_brand_by_id(db, brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    plan = brand.plan or "expired"
    limits = PLAN_LIMITS.get(plan, PLAN_LIMITS["expired"])

    result = {
        "plan": plan,
        "chat_enabled": limits["chat_enabled"],
        "daily_limit": limits["daily_messages"],
        "model_strategy": limits["model"],
    }

    # Trial info
    if plan == "trial":
        trial_end = brand.created_at + timedelta(days=TRIAL_DAYS)
        days_left = (trial_end - datetime.now(timezone.utc)).days
        if days_left < 0:
            # Auto-expire
            brand.plan = "expired"
            await db.commit()
            result["plan"] = "expired"
            result["chat_enabled"] = False
            result["reports_enabled"] = False
            result["trial_expired"] = True
        else:
            result["trial_days_left"] = max(0, days_left)

    # Usage (for plans with daily limits)
    if limits["daily_messages"] > 0:
        today = date.today().isoformat()
        used = brand.daily_messages_used if brand.last_message_date == today else 0
        result["daily_used"] = used
        result["daily_remaining"] = max(0, limits["daily_messages"] - used)

    return result


@router.post("/plan")
async def update_plan(
    req: UpdatePlanRequest,
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    """Update brand plan. In production, called by payment webhook."""
    if req.plan not in PLAN_LIMITS:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid plan. Choose from: {', '.join(PLAN_LIMITS.keys())}",
        )

    brand = await get_brand_by_id(db, brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    brand.plan = req.plan
    await db.commit()
    return {"plan": brand.plan, "limits": PLAN_LIMITS[req.plan]}
