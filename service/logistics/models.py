from pydantic import BaseModel
from typing import Optional
from datetime import datetime
from enum import Enum


class LogisticsProvider(str, Enum):
    SHIPROCKET = "shiprocket"
    DELHIVERY = "delhivery"
    XPRESSBEES = "xpressbees"
    BLUEDART = "bluedart"
    ECOM_EXPRESS = "ecom_express"
    DTDC = "dtdc"
    SHADOWFAX = "shadowfax"


class ShipmentStatus(str, Enum):
    CREATED = "created"
    PICKED_UP = "picked_up"
    IN_TRANSIT = "in_transit"
    OUT_FOR_DELIVERY = "out_for_delivery"
    DELIVERED = "delivered"
    RTO_INITIATED = "rto_initiated"
    RTO_DELIVERED = "rto_delivered"
    CANCELLED = "cancelled"
    LOST = "lost"


class Shipment(BaseModel):
    awb: str
    order_id: str
    provider: LogisticsProvider
    status: ShipmentStatus
    origin_city: str
    destination_city: str
    destination_state: Optional[str] = None
    destination_pincode: str
    weight_grams: Optional[float] = None
    payment_mode: str  # COD or PREPAID
    shipping_cost: float
    cod_amount: Optional[float] = None
    created_at: datetime
    delivered_at: Optional[datetime] = None
    expected_delivery: Optional[datetime] = None
    is_rto: bool = False
    days_in_transit: Optional[int] = None


class ProviderPerformance(BaseModel):
    provider: LogisticsProvider
    total_shipments: int
    delivered: int
    rto_count: int
    in_transit: int
    delivery_rate: float  # % delivered
    rto_rate: float  # % RTO
    avg_delivery_days: float
    avg_shipping_cost: float
    cod_shipments: int
    prepaid_shipments: int
    cod_rto_rate: float
    prepaid_rto_rate: float


class CityDeliveryMetric(BaseModel):
    city: str
    state: str
    total_shipments: int
    delivered: int
    rto_count: int
    rto_rate: float
    avg_delivery_days: float
    is_metro: bool


class PincodeRTOMetric(BaseModel):
    pincode: str
    city: str
    shipments: int
    rto_count: int
    rto_rate: float


class NDRMetric(BaseModel):
    """Non-Delivery Report metrics."""
    total_ndr: int
    reattempt_success: int
    reattempt_success_rate: float
    rto_after_ndr: int
    common_reasons: list[dict]  # [{"reason": "Customer not available", "count": 42}, ...]


class WeightDisputeMetric(BaseModel):
    total_disputes: int
    overcharged_amount: float
    resolved: int
    pending: int


class LogisticsInsight(BaseModel):
    """Unified logistics view across all connected providers."""
    total_shipments: int
    total_delivered: int
    total_rto: int
    total_in_transit: int
    overall_delivery_rate: float
    overall_rto_rate: float
    avg_delivery_days: float
    total_shipping_cost: float
    avg_shipping_cost: float
    cod_rto_rate: float
    prepaid_rto_rate: float
    provider_breakdown: list[ProviderPerformance]
    city_breakdown: list[CityDeliveryMetric]
    top_rto_pincodes: list[PincodeRTOMetric]
    ndr_metrics: Optional[NDRMetric] = None
    weight_disputes: Optional[WeightDisputeMetric] = None


class LogisticsConnectRequest(BaseModel):
    brand_id: str
    provider: LogisticsProvider
    # Different providers need different creds
    api_token: Optional[str] = None  # Delhivery, Xpressbees, BlueDart, DTDC
    email: Optional[str] = None  # Shiprocket
    password: Optional[str] = None  # Shiprocket
    client_id: Optional[str] = None  # Ecom Express
    username: Optional[str] = None  # Shadowfax, Ecom Express
