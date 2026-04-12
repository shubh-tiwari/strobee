from pydantic import BaseModel
from typing import Optional
from datetime import datetime


# ─── OAuth ───────────────────────────────────────────────────────────────────


class ShopifyConnectRequest(BaseModel):
    brand_id: str
    shop_domain: str  # e.g. mybrand.myshopify.com


class ShopifyOAuthCallback(BaseModel):
    code: str
    shop: str
    hmac: str
    timestamp: str


# ─── Orders & Revenue ────────────────────────────────────────────────────────


class ShopifyOrderSummary(BaseModel):
    total_orders: int
    total_revenue: float
    avg_order_value: float
    total_refunds: float
    net_revenue: float  # revenue - refunds
    # Payment split
    prepaid_orders: int
    cod_orders: int
    prepaid_revenue: float
    cod_revenue: float
    prepaid_pct: float  # % of orders that are prepaid
    # Returns
    returned_orders: int
    return_rate: float
    # Cancellations
    cancelled_orders: int
    # Growth
    previous_period_revenue: Optional[float] = None
    revenue_growth_pct: Optional[float] = None


class ShopifyTopSKU(BaseModel):
    product_id: str
    product_title: str
    variant_title: Optional[str] = None
    sku: str
    units_sold: int
    revenue: float
    avg_price: float
    return_count: int
    return_rate: float


class ShopifyCityBreakdown(BaseModel):
    city: str
    state: str
    orders: int
    revenue: float
    cod_orders: int
    prepaid_orders: int
    cod_pct: float


class ShopifyWeeklyTrend(BaseModel):
    week_start: str  # ISO date
    orders: int
    revenue: float
    avg_order_value: float


class ShopifyDailyTrend(BaseModel):
    date: str
    orders: int
    revenue: float


# ─── Products ────────────────────────────────────────────────────────────────


class ShopifyProduct(BaseModel):
    product_id: str
    title: str
    status: str  # active, draft, archived
    variants_count: int
    total_inventory: int
    price_range: str  # "₹499 - ₹1299"
    created_at: datetime
    tags: list[str] = []


# ─── Customers ───────────────────────────────────────────────────────────────


class ShopifyCustomerSummary(BaseModel):
    total_customers: int
    new_customers: int  # first order in period
    returning_customers: int
    repeat_rate: float
    avg_lifetime_value: float
    top_cities: list[dict]  # [{"city": "Mumbai", "customers": 120}]


# ─── Full Insight ────────────────────────────────────────────────────────────


class ShopifyInsight(BaseModel):
    shop_domain: str
    period_days: int
    order_summary: ShopifyOrderSummary
    top_skus: list[ShopifyTopSKU]
    city_breakdown: list[ShopifyCityBreakdown]
    weekly_trends: list[ShopifyWeeklyTrend]
    customer_summary: Optional[ShopifyCustomerSummary] = None
    products_count: int = 0
    active_products: int = 0


# ─── Webhook ─────────────────────────────────────────────────────────────────


class ShopifyWebhookOrder(BaseModel):
    """Payload shape for Shopify order webhook (simplified)."""
    id: int
    order_number: int
    total_price: str
    financial_status: str
    fulfillment_status: Optional[str] = None
    gateway: Optional[str] = None
