"""
Brand profile routes — reads / updates the segmentation fields added in Alembic
revision f2f91509f16b (category, gross_margin_pct, primary_market_tier).

Used by the settings-page form and the dashboard "complete your profile" banner.
Downstream: service/chat/recommendations.py (Batch 3C) uses these fields to pick
category-appropriate thresholds instead of generic hardcoded ones.
"""

from typing import Optional

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, Field, field_validator
from sqlalchemy.ext.asyncio import AsyncSession

from service.auth.deps import get_current_brand
from service.database import get_db
from service.db.crud import get_brand_by_id

router = APIRouter()


# Valid enum-like values. Kept in sync with the model comments in service/db/models.py
# and the BENCHMARKS table in service/chat/benchmarks.py (added in Batch 3C).
CATEGORIES = {
    "skincare", "fashion", "fmcg", "electronics",
    "wellness", "supplements", "home", "other",
}
MARKET_TIERS = {"metro", "tier2", "tier3", "mixed"}


class BrandProfile(BaseModel):
    name: str
    email: str
    category: Optional[str] = None
    gross_margin_pct: Optional[int] = None
    primary_market_tier: Optional[str] = None
    profile_complete: bool  # True iff category AND primary_market_tier are set


class UpdateBrandProfileRequest(BaseModel):
    # Explicit null clears a field. Omitted field = leave unchanged.
    category: Optional[str] = Field(default=None)
    gross_margin_pct: Optional[int] = Field(default=None, ge=0, le=100)
    primary_market_tier: Optional[str] = Field(default=None)

    @field_validator("category")
    @classmethod
    def _check_category(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        if v not in CATEGORIES:
            raise ValueError(f"Invalid category. Choose from: {sorted(CATEGORIES)}")
        return v

    @field_validator("primary_market_tier")
    @classmethod
    def _check_tier(cls, v: Optional[str]) -> Optional[str]:
        if v is None or v == "":
            return None
        if v not in MARKET_TIERS:
            raise ValueError(f"Invalid market tier. Choose from: {sorted(MARKET_TIERS)}")
        return v


def _to_profile(brand) -> BrandProfile:
    return BrandProfile(
        name=brand.name,
        email=brand.email,
        category=brand.category,
        gross_margin_pct=brand.gross_margin_pct,
        primary_market_tier=brand.primary_market_tier,
        profile_complete=bool(brand.category and brand.primary_market_tier),
    )


@router.get("/profile", response_model=BrandProfile)
async def get_profile(
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    brand = await get_brand_by_id(db, brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")
    return _to_profile(brand)


@router.put("/profile", response_model=BrandProfile)
async def update_profile(
    req: UpdateBrandProfileRequest,
    brand_id: str = Depends(get_current_brand),
    db: AsyncSession = Depends(get_db),
):
    brand = await get_brand_by_id(db, brand_id)
    if not brand:
        raise HTTPException(status_code=404, detail="Brand not found")

    # Partial update — only touch fields the client explicitly sent.
    # model_fields_set tracks which keys were present in the JSON body,
    # distinguishing "send null to clear" from "didn't send the field at all".
    sent = req.model_fields_set
    if "category" in sent:
        brand.category = req.category
    if "gross_margin_pct" in sent:
        brand.gross_margin_pct = req.gross_margin_pct
    if "primary_market_tier" in sent:
        brand.primary_market_tier = req.primary_market_tier

    await db.commit()
    await db.refresh(brand)
    return _to_profile(brand)
