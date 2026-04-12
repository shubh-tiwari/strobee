from pydantic import BaseModel
from typing import Optional
from datetime import date


class ZeptoProduct(BaseModel):
    product_name: str
    sku_id: str
    category: str
    mrp: float
    selling_price: float
    units_sold: int
    revenue: float
    returns: int
    return_rate: float


class ZeptoAdMetric(BaseModel):
    campaign_name: str
    spend: float
    impressions: int
    clicks: int
    ctr: float
    orders: int
    revenue: float
    roas: float
    acos: float


class ZeptoCityBreakdown(BaseModel):
    city: str
    orders: int
    revenue: float
    avg_delivery_time_mins: Optional[float] = None


class ZeptoInsight(BaseModel):
    platform: str = "zepto"
    date_range: str
    total_revenue: float
    total_orders: int
    total_units: int
    avg_order_value: float
    return_rate: float
    products: list[ZeptoProduct]
    ad_metrics: list[ZeptoAdMetric]
    city_breakdown: list[ZeptoCityBreakdown]
    total_ad_spend: float
    total_ad_revenue: float
    blended_roas: float


class ZeptoUploadResponse(BaseModel):
    status: str
    rows_parsed: int
    insight: ZeptoInsight
