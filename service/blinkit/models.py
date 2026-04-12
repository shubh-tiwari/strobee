from pydantic import BaseModel
from typing import Optional


class BlinkitProduct(BaseModel):
    product_name: str
    sku_id: str
    category: str
    mrp: float
    selling_price: float
    units_sold: int
    revenue: float
    returns: int
    return_rate: float
    inventory_days: Optional[int] = None  # Days of stock left


class BlinkitAdMetric(BaseModel):
    campaign_name: str
    ad_type: str  # search_ads, display_ads, brand_ads
    spend: float
    impressions: int
    clicks: int
    ctr: float
    orders: int
    revenue: float
    roas: float
    acos: float


class BlinkitCityBreakdown(BaseModel):
    city: str
    orders: int
    revenue: float


class BlinkitInsight(BaseModel):
    platform: str = "blinkit"
    date_range: str
    total_revenue: float
    total_orders: int
    total_units: int
    avg_order_value: float
    return_rate: float
    products: list[BlinkitProduct]
    ad_metrics: list[BlinkitAdMetric]
    city_breakdown: list[BlinkitCityBreakdown]
    total_ad_spend: float
    total_ad_revenue: float
    blended_roas: float
    # Blinkit-specific
    fill_rate: Optional[float] = None  # % of orders fulfilled vs placed
    avg_delivery_time_mins: Optional[float] = None


class BlinkitUploadResponse(BaseModel):
    status: str
    rows_parsed: int
    insight: BlinkitInsight
