"""
Rate limiting dependency for chat endpoint.
Checks plan access: free users can't chat, trial users expire after 14 days.
"""

from datetime import date, datetime, timedelta, timezone

from fastapi import Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession

from service.database import get_db
from service.auth.deps import get_current_brand
from service.db.crud import get_brand_by_id
from service.plans import PLAN_LIMITS, TRIAL_DAYS


async def check_chat_limit(
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
) -> str:
    """
    Check if brand can use chat.
    - Free: no chat access (reports only)
    - Trial: full access for 14 days, then downgrade to free
    - Pro: unlimited
    """
    brand = await get_brand_by_id(db, brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    plan = brand.plan or "free"

    # Auto-expire trial
    if plan == "trial":
        trial_end = brand.created_at + timedelta(days=TRIAL_DAYS)
        if datetime.now(timezone.utc) > trial_end:
            brand.plan = "expired"
            plan = "expired"
            await db.commit()

    limits = PLAN_LIMITS.get(plan, PLAN_LIMITS["expired"])

    if not limits["chat_enabled"]:
        raise HTTPException(
            status_code=403,
            detail="Chat is available on the Pro plan. Your weekly reports are still active — upgrade to ask follow-up questions.",
        )

    max_daily = limits["daily_messages"]
    if max_daily == -1:
        return brand_id  # unlimited

    today = date.today().isoformat()
    if brand.last_message_date != today:
        brand.daily_messages_used = 0
        brand.last_message_date = today

    if brand.daily_messages_used >= max_daily:
        raise HTTPException(
            status_code=429,
            detail=f"Daily message limit reached ({max_daily}/day on {plan} plan). Upgrade for more.",
        )

    brand.daily_messages_used += 1
    await db.commit()
    return brand_id
