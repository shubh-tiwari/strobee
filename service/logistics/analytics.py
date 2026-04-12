"""
Logistics analytics — computes delivery performance, RTO analysis,
city breakdown, and provider comparison from raw shipments.
"""

from collections import defaultdict
from service.logistics.models import (
    Shipment,
    ShipmentStatus,
    LogisticsProvider,
    ProviderPerformance,
    CityDeliveryMetric,
    PincodeRTOMetric,
    LogisticsInsight,
)
from service.logistics.providers import _is_metro


def compute_provider_performance(
    shipments: list[Shipment], provider: LogisticsProvider
) -> ProviderPerformance:
    """Compute delivery metrics for a single provider."""
    provider_shipments = [s for s in shipments if s.provider == provider]
    total = len(provider_shipments)
    if total == 0:
        return ProviderPerformance(
            provider=provider, total_shipments=0, delivered=0, rto_count=0,
            in_transit=0, delivery_rate=0, rto_rate=0, avg_delivery_days=0,
            avg_shipping_cost=0, cod_shipments=0, prepaid_shipments=0,
            cod_rto_rate=0, prepaid_rto_rate=0,
        )

    delivered = [s for s in provider_shipments if s.status == ShipmentStatus.DELIVERED]
    rto = [s for s in provider_shipments if s.status in (ShipmentStatus.RTO_INITIATED, ShipmentStatus.RTO_DELIVERED)]
    in_transit = [s for s in provider_shipments if s.status in (ShipmentStatus.IN_TRANSIT, ShipmentStatus.OUT_FOR_DELIVERY)]
    cod = [s for s in provider_shipments if s.payment_mode == "COD"]
    prepaid = [s for s in provider_shipments if s.payment_mode == "PREPAID"]
    cod_rto = [s for s in cod if s.is_rto]
    prepaid_rto = [s for s in prepaid if s.is_rto]

    # Avg delivery days (only for delivered shipments with timestamps)
    delivery_days = []
    for s in delivered:
        if s.delivered_at and s.created_at:
            diff = (s.delivered_at - s.created_at).total_seconds() / 86400
            if 0 < diff < 60:  # sanity check
                delivery_days.append(diff)

    total_shipping = sum(s.shipping_cost for s in provider_shipments)

    return ProviderPerformance(
        provider=provider,
        total_shipments=total,
        delivered=len(delivered),
        rto_count=len(rto),
        in_transit=len(in_transit),
        delivery_rate=round((len(delivered) / total) * 100, 2),
        rto_rate=round((len(rto) / total) * 100, 2),
        avg_delivery_days=round(sum(delivery_days) / len(delivery_days), 1) if delivery_days else 0,
        avg_shipping_cost=round(total_shipping / total, 2),
        cod_shipments=len(cod),
        prepaid_shipments=len(prepaid),
        cod_rto_rate=round((len(cod_rto) / len(cod)) * 100, 2) if cod else 0,
        prepaid_rto_rate=round((len(prepaid_rto) / len(prepaid)) * 100, 2) if prepaid else 0,
    )


def compute_city_breakdown(shipments: list[Shipment]) -> list[CityDeliveryMetric]:
    """Group shipments by destination city and compute delivery metrics."""
    city_groups: dict[str, list[Shipment]] = defaultdict(list)
    for s in shipments:
        city = s.destination_city.strip().title() if s.destination_city else "Unknown"
        city_groups[city].append(s)

    metrics = []
    for city, group in city_groups.items():
        total = len(group)
        delivered = sum(1 for s in group if s.status == ShipmentStatus.DELIVERED)
        rto = sum(1 for s in group if s.is_rto)
        delivery_days = []
        for s in group:
            if s.status == ShipmentStatus.DELIVERED and s.delivered_at and s.created_at:
                diff = (s.delivered_at - s.created_at).total_seconds() / 86400
                if 0 < diff < 60:
                    delivery_days.append(diff)

        state = group[0].destination_state or ""

        metrics.append(CityDeliveryMetric(
            city=city,
            state=state,
            total_shipments=total,
            delivered=delivered,
            rto_count=rto,
            rto_rate=round((rto / total) * 100, 2) if total > 0 else 0,
            avg_delivery_days=round(sum(delivery_days) / len(delivery_days), 1) if delivery_days else 0,
            is_metro=_is_metro(city),
        ))

    return sorted(metrics, key=lambda m: m.total_shipments, reverse=True)


def compute_rto_pincodes(shipments: list[Shipment], top_n: int = 20) -> list[PincodeRTOMetric]:
    """Find pincodes with highest RTO rates (min 5 shipments)."""
    pin_groups: dict[str, list[Shipment]] = defaultdict(list)
    for s in shipments:
        if s.destination_pincode:
            pin_groups[s.destination_pincode].append(s)

    metrics = []
    for pin, group in pin_groups.items():
        total = len(group)
        if total < 5:
            continue
        rto = sum(1 for s in group if s.is_rto)
        rto_rate = round((rto / total) * 100, 2)
        city = group[0].destination_city or "Unknown"
        metrics.append(PincodeRTOMetric(
            pincode=pin, city=city, shipments=total, rto_count=rto, rto_rate=rto_rate,
        ))

    return sorted(metrics, key=lambda m: m.rto_rate, reverse=True)[:top_n]


def build_logistics_insight(shipments: list[Shipment]) -> LogisticsInsight:
    """Build unified logistics insight from all provider shipments."""
    total = len(shipments)
    if total == 0:
        return LogisticsInsight(
            total_shipments=0, total_delivered=0, total_rto=0, total_in_transit=0,
            overall_delivery_rate=0, overall_rto_rate=0, avg_delivery_days=0,
            total_shipping_cost=0, avg_shipping_cost=0, cod_rto_rate=0,
            prepaid_rto_rate=0, provider_breakdown=[], city_breakdown=[],
            top_rto_pincodes=[],
        )

    delivered = sum(1 for s in shipments if s.status == ShipmentStatus.DELIVERED)
    rto = sum(1 for s in shipments if s.is_rto)
    in_transit = sum(1 for s in shipments if s.status in (ShipmentStatus.IN_TRANSIT, ShipmentStatus.OUT_FOR_DELIVERY))
    total_cost = sum(s.shipping_cost for s in shipments)

    cod = [s for s in shipments if s.payment_mode == "COD"]
    prepaid = [s for s in shipments if s.payment_mode == "PREPAID"]
    cod_rto = sum(1 for s in cod if s.is_rto)
    prepaid_rto = sum(1 for s in prepaid if s.is_rto)

    delivery_days = []
    for s in shipments:
        if s.status == ShipmentStatus.DELIVERED and s.delivered_at and s.created_at:
            diff = (s.delivered_at - s.created_at).total_seconds() / 86400
            if 0 < diff < 60:
                delivery_days.append(diff)

    # Provider breakdown
    providers_seen = set(s.provider for s in shipments)
    provider_breakdown = [
        compute_provider_performance(shipments, p) for p in providers_seen
    ]

    return LogisticsInsight(
        total_shipments=total,
        total_delivered=delivered,
        total_rto=rto,
        total_in_transit=in_transit,
        overall_delivery_rate=round((delivered / total) * 100, 2),
        overall_rto_rate=round((rto / total) * 100, 2),
        avg_delivery_days=round(sum(delivery_days) / len(delivery_days), 1) if delivery_days else 0,
        total_shipping_cost=round(total_cost, 2),
        avg_shipping_cost=round(total_cost / total, 2),
        cod_rto_rate=round((cod_rto / len(cod)) * 100, 2) if cod else 0,
        prepaid_rto_rate=round((prepaid_rto / len(prepaid)) * 100, 2) if prepaid else 0,
        provider_breakdown=sorted(provider_breakdown, key=lambda p: p.total_shipments, reverse=True),
        city_breakdown=compute_city_breakdown(shipments),
        top_rto_pincodes=compute_rto_pincodes(shipments),
    )
