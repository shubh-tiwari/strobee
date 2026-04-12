from pydantic import BaseModel
from typing import Optional
from datetime import datetime


class FlipkartConnectRequest(BaseModel):
    brand_id: str
    client_id: str
    client_secret: str


class FlipkartTokenResponse(BaseModel):
    access_token: str
    expires_in: int
    token_type: str


class FlipkartOrder(BaseModel):
    order_id: str
    order_date: datetime
    status: str  # APPROVED, PACKED, SHIPPED, DELIVERED, CANCELLED, RETURNED
    sku: str
    product_title: str
    quantity: int
    selling_price: float
    shipping_city: Optional[str] = None
    shipping_state: Optional[str] = None
    fulfilment_type: str  # FA (Flipkart Assured) or NON_FA


class FlipkartOrderSummary(BaseModel):
    total_orders: int
    total_revenue: float
    units_sold: int
    avg_order_value: float
    cancelled_orders: int
    returned_orders: int
    return_rate: float
    delivered_orders: int
    delivery_rate: float
    top_cities: list[dict]  # [{"city": "Mumbai", "orders": 120}, ...]


class FlipkartListing(BaseModel):
    listing_id: str
    sku: str
    product_title: str
    mrp: float
    selling_price: float
    stock: int
    fulfillment_type: str
    state: str  # ACTIVE, INACTIVE


class FlipkartAdCampaign(BaseModel):
    campaign_id: str
    campaign_name: str
    campaign_type: str  # PLA (Product Listing Ads), PCA (Product Context Ads)
    status: str
    daily_budget: float
    spend: float
    revenue: float
    roas: float
    impressions: int
    clicks: int
    orders: int


class FlipkartAccountInsight(BaseModel):
    order_summary: FlipkartOrderSummary
    active_listings: int
    out_of_stock_listings: int
    top_listings: list[FlipkartListing]
    ad_campaigns: list[FlipkartAdCampaign]
    total_ad_spend: float
    total_ad_revenue: float
    blended_roas: float
