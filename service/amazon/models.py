from pydantic import BaseModel
from typing import Optional
from datetime import date


class AmazonConnectRequest(BaseModel):
    brand_id: str
    refresh_token: str
    seller_id: str
    marketplace_id: str = "A21TJRUUN4KGV"  # Amazon.in


class AmazonOrderSummary(BaseModel):
    total_orders: int
    total_revenue: float
    units_sold: int
    avg_order_value: float
    cancelled_orders: int
    returned_orders: int
    return_rate: float


class AmazonProduct(BaseModel):
    asin: str
    sku: str
    title: str
    price: float
    quantity_available: int
    fulfillment_channel: str  # AFN (FBA) or MFN (self-fulfilled)
    status: str


class AmazonAdCampaign(BaseModel):
    campaign_id: str
    campaign_name: str
    campaign_type: str  # SP (Sponsored Products), SB (Brands), SD (Display)
    state: str
    daily_budget: float
    spend: float
    sales: float
    acos: float  # ACoS = spend/sales * 100
    roas: float
    impressions: int
    clicks: int
    orders: int


class AmazonAccountInsight(BaseModel):
    seller_id: str
    marketplace: str
    order_summary: AmazonOrderSummary
    top_products: list[AmazonProduct]
    ad_campaigns: list[AmazonAdCampaign]
    total_ad_spend: float
    total_ad_sales: float
    blended_acos: float
    blended_tacos: float  # TACoS = total ad spend / total revenue * 100


class AmazonSalesMetric(BaseModel):
    date: date
    ordered_revenue: float
    ordered_units: int
    sessions: int
    conversion_rate: float
    page_views: int
