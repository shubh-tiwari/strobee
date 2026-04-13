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

    # Per-platform age of the underlying cached data in seconds. None = freshly
    # fetched (or age unknown). Populated by aggregator via get_cache_age_seconds.
    # Prompts.py renders this so Claude can caveat stale answers.
    data_age_seconds: dict[str, Optional[int]] = {}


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
    # Aggregated totals — channel-distinct only (Shopify + Amazon + Flipkart + Zepto + Blinkit).
    # Meta/Google report *attributed* revenue that overlaps with Shopify; do NOT add them here.
    total_ad_spend: float = 0
    total_revenue: float = 0
    total_orders: int = 0

    # Cross-channel
    # ROAS after subtracting RTO shipping loss. NOT contribution-margin ROAS —
    # does not net out COGS, payment fees, coupons, or post-delivery returns.
    # Use `contribution_roas` below for the honest profitability metric.
    roas_after_rto: Optional[float] = None

    # Contribution-margin ROAS. Only populated when brand.gross_margin_pct is set.
    # Formula: ((total_revenue - rto_loss) * margin_pct/100) / total_ad_spend
    # This is the "am I actually making money" number. <1.0 = losing on each ad rupee.
    # Still excludes payment fees / coupons — treat as a close upper bound on true
    # contribution ROAS, not a CFO-grade number.
    contribution_roas: Optional[float] = None
    # Echo the margin % we used so the prompt/frontend can explain the computation
    # ("based on 55% margin you set in profile").
    gross_margin_used_pct: Optional[int] = None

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

    # Per-platform attributed revenue / orders.
    # These are NOT added into total_revenue / total_orders — they overlap with Shopify
    # (Meta/Google drive traffic to Shopify; the same order appears in both). Kept here
    # for per-channel ROAS display and sanity checks only.
    meta_attributed_revenue: float = 0
    meta_attributed_orders: int = 0
    google_attributed_revenue: float = 0
    google_attributed_orders: int = 0

    # True if Meta's attributed revenue exceeds Shopify's net_revenue by >20% —
    # indicates over-attribution or pixel/Shopify mismatch worth flagging.
    meta_over_attribution_warning: bool = False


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
