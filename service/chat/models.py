from pydantic import BaseModel
from typing import Optional
from datetime import datetime, timezone

from service.shopify.models import ShopifyInsight
from service.meta.models import MetaAccountInsight
from service.google.models import GoogleAccountInsight
from service.amazon.models import AmazonAccountInsight
from service.flipkart.models import FlipkartAccountInsight
from service.zepto.models import ZeptoInsight
from service.blinkit.models import BlinkitInsight
from service.logistics.models import LogisticsInsight


# ─── Request / Response ──────────────────────────────────────────────────────


class ChatRequest(BaseModel):
    message: str
    days: int = 30  # lookback period for data
    conversation_id: Optional[str] = None


class ChatMessage(BaseModel):
    role: str  # "user" | "assistant"
    content: str
    timestamp: datetime = datetime.now(timezone.utc)


class Conversation(BaseModel):
    id: str
    brand_id: str
    messages: list[ChatMessage] = []
    updated_at: datetime = datetime.now(timezone.utc)


# ─── Unified Snapshot ────────────────────────────────────────────────────────


class UnifiedSnapshot(BaseModel):
    """All platform data merged into one object for prompt injection."""

    shopify: Optional[ShopifyInsight] = None
    meta: Optional[MetaAccountInsight] = None
    google: Optional[GoogleAccountInsight] = None
    amazon: Optional[AmazonAccountInsight] = None
    flipkart: Optional[FlipkartAccountInsight] = None
    zepto: Optional[ZeptoInsight] = None
    blinkit: Optional[BlinkitInsight] = None
    logistics: Optional[LogisticsInsight] = None


# ─── Derived Metrics ─────────────────────────────────────────────────────────


class CityProfitability(BaseModel):
    city: str
    revenue: float
    rto_rate: float
    rto_loss: float
    net_contribution: float


class ProviderScore(BaseModel):
    provider: str
    score: float  # 0-100
    delivery_rate: float
    rto_rate: float
    avg_delivery_days: float
    avg_cost: float
    recommendation: str  # "keep" | "reduce" | "switch"


class DerivedMetrics(BaseModel):
    # Aggregated totals
    total_ad_spend: float = 0
    total_revenue: float = 0
    total_orders: int = 0

    # Cross-channel
    true_roas: Optional[float] = None
    true_cac: Optional[float] = None
    blended_tacos: Optional[float] = None
    rto_loss: float = 0
    cod_profitability_impact: Optional[float] = None

    # Breakdowns
    city_profitability: list[CityProfitability] = []
    provider_efficiency: list[ProviderScore] = []

    # Per-platform ad spend
    meta_spend: float = 0
    google_spend: float = 0
    amazon_ad_spend: float = 0
    flipkart_ad_spend: float = 0
    zepto_ad_spend: float = 0
    blinkit_ad_spend: float = 0


# ─── Alerts ──────────────────────────────────────────────────────────────────


class Alert(BaseModel):
    severity: str  # "critical" | "warning" | "info"
    category: str  # "campaign" | "rto" | "inventory" | "margin" | "festival" | "qcommerce"
    title: str
    detail: str
    action: str  # recommended next step


# ─── Snapshot + Computed Response ────────────────────────────────────────────


class BrandSnapshot(BaseModel):
    """Full computed snapshot for a brand — exposed via /snapshot endpoint."""

    snapshot: UnifiedSnapshot
    metrics: DerivedMetrics
    alerts: list[Alert]
