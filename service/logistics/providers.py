"""
Individual logistics provider API clients.
Each provider has different auth and endpoints but we normalise to Shipment model.
"""

import httpx
from abc import ABC, abstractmethod
from datetime import datetime, timedelta, timezone
from service.logistics.models import Shipment, ShipmentStatus, LogisticsProvider

# ─── Indian metro cities for classification ──────────────────────────────────
METRO_CITIES = {
    "mumbai", "delhi", "bangalore", "bengaluru", "hyderabad", "chennai",
    "kolkata", "pune", "ahmedabad", "new delhi", "gurgaon", "gurugram",
    "noida", "ghaziabad", "navi mumbai", "thane",
}


def _is_metro(city: str) -> bool:
    return city.strip().lower() in METRO_CITIES


def _normalise_status(raw: str, provider: LogisticsProvider) -> ShipmentStatus:
    """Map provider-specific status strings to unified ShipmentStatus."""
    raw_lower = raw.strip().lower()

    delivered_terms = {"delivered", "dlvd", "dl", "pod_uploaded"}
    rto_terms = {"rto", "rto_initiated", "rto initiated", "rto_intransit", "rto_delivered",
                 "rto delivered", "returned", "rts"}
    transit_terms = {"in_transit", "in transit", "intransit", "reached_hub", "in-transit",
                     "manifested", "dispatched", "shipped"}
    ofd_terms = {"out_for_delivery", "out for delivery", "ofd"}
    pickup_terms = {"picked_up", "picked up", "pickup_done", "picked"}
    cancelled_terms = {"cancelled", "canceled", "cancel"}
    lost_terms = {"lost", "missing", "damaged"}

    if raw_lower in delivered_terms:
        return ShipmentStatus.DELIVERED
    if raw_lower in rto_terms:
        if "delivered" in raw_lower:
            return ShipmentStatus.RTO_DELIVERED
        return ShipmentStatus.RTO_INITIATED
    if raw_lower in ofd_terms:
        return ShipmentStatus.OUT_FOR_DELIVERY
    if raw_lower in transit_terms:
        return ShipmentStatus.IN_TRANSIT
    if raw_lower in pickup_terms:
        return ShipmentStatus.PICKED_UP
    if raw_lower in cancelled_terms:
        return ShipmentStatus.CANCELLED
    if raw_lower in lost_terms:
        return ShipmentStatus.LOST
    return ShipmentStatus.IN_TRANSIT  # default fallback


class BaseLogisticsProvider(ABC):
    """Abstract base for all logistics providers."""

    provider: LogisticsProvider

    @abstractmethod
    async def authenticate(self) -> None:
        pass

    @abstractmethod
    async def get_shipments(self, days: int = 30) -> list[Shipment]:
        pass

    async def close(self):
        if hasattr(self, "_client"):
            await self._client.aclose()


# ─── Shiprocket ──────────────────────────────────────────────────────────────

class ShiprocketProvider(BaseLogisticsProvider):
    """
    Shiprocket API.
    Auth: email + password → JWT (valid 10 days).
    Docs: https://apidocs.shiprocket.in/
    """
    provider = LogisticsProvider.SHIPROCKET
    BASE_URL = "https://apiv2.shiprocket.in/v1/external"

    def __init__(self, email: str, password: str):
        self.email = email
        self.password = password
        self._token: str | None = None
        self._client = httpx.AsyncClient(timeout=30)

    async def authenticate(self) -> None:
        resp = await self._client.post(
            f"{self.BASE_URL}/auth/login",
            json={"email": self.email, "password": self.password},
        )
        resp.raise_for_status()
        self._token = resp.json()["token"]

    async def _headers(self) -> dict:
        if not self._token:
            await self.authenticate()
        return {"Authorization": f"Bearer {self._token}", "Content-Type": "application/json"}

    async def get_shipments(self, days: int = 30) -> list[Shipment]:
        headers = await self._headers()
        all_shipments: list[Shipment] = []
        page = 1

        while True:
            resp = await self._client.get(
                f"{self.BASE_URL}/shipments",
                headers=headers,
                params={"page": page, "per_page": 200},
            )
            resp.raise_for_status()
            data = resp.json().get("data", [])
            if not data:
                break

            cutoff = datetime.now(timezone.utc) - timedelta(days=days)
            for s in data:
                created = datetime.fromisoformat(s.get("created_at", "").replace("Z", "+00:00"))
                if created.replace(tzinfo=None) < cutoff:
                    continue

                status = _normalise_status(s.get("status", ""), self.provider)
                is_rto = status in (ShipmentStatus.RTO_INITIATED, ShipmentStatus.RTO_DELIVERED)

                delivered_at = None
                if s.get("delivered_date"):
                    delivered_at = datetime.fromisoformat(s["delivered_date"].replace("Z", "+00:00"))

                all_shipments.append(Shipment(
                    awb=str(s.get("awb_code", "")),
                    order_id=str(s.get("order_id", "")),
                    provider=self.provider,
                    status=status,
                    origin_city=s.get("pickup_city", ""),
                    destination_city=s.get("customer_city", ""),
                    destination_state=s.get("customer_state"),
                    destination_pincode=str(s.get("customer_pincode", "")),
                    weight_grams=float(s.get("weight", 0)) * 1000 if s.get("weight") else None,
                    payment_mode="COD" if s.get("payment_method") == "COD" else "PREPAID",
                    shipping_cost=float(s.get("total", 0)),
                    cod_amount=float(s.get("cod_amount", 0)) if s.get("cod_amount") else None,
                    created_at=created,
                    delivered_at=delivered_at,
                    is_rto=is_rto,
                ))

            page += 1
            if len(data) < 200:
                break

        return all_shipments


# ─── Delhivery ───────────────────────────────────────────────────────────────

class DelhiveryProvider(BaseLogisticsProvider):
    """
    Delhivery API.
    Auth: API token (static, no expiry).
    Docs: https://dlv-api.delhivery.com/
    """
    provider = LogisticsProvider.DELHIVERY
    BASE_URL = "https://track.delhivery.com/api"

    def __init__(self, api_token: str):
        self.api_token = api_token
        self._client = httpx.AsyncClient(timeout=30)

    async def authenticate(self) -> None:
        pass  # Static token, no auth flow

    def _headers(self) -> dict:
        return {"Authorization": f"Token {self.api_token}", "Content-Type": "application/json"}

    async def get_shipments(self, days: int = 30) -> list[Shipment]:
        headers = self._headers()
        all_shipments: list[Shipment] = []
        date_from = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")

        # Delhivery packages endpoint with date filter
        page = 1
        while True:
            resp = await self._client.get(
                f"{self.BASE_URL}/p/packing_slip",
                headers=headers,
                params={
                    "page": page,
                    "page_size": 200,
                    "date_from": date_from,
                },
            )
            resp.raise_for_status()
            packages = resp.json().get("data", [])
            if not packages:
                break

            for p in packages:
                status = _normalise_status(p.get("status", ""), self.provider)
                is_rto = status in (ShipmentStatus.RTO_INITIATED, ShipmentStatus.RTO_DELIVERED)

                created = datetime.fromisoformat(p.get("created_at", datetime.now(timezone.utc).isoformat()))
                delivered_at = None
                if p.get("delivered_date"):
                    delivered_at = datetime.fromisoformat(p["delivered_date"])

                all_shipments.append(Shipment(
                    awb=str(p.get("waybill", "")),
                    order_id=str(p.get("refnum", "")),
                    provider=self.provider,
                    status=status,
                    origin_city=p.get("origin_city", ""),
                    destination_city=p.get("destination_city", ""),
                    destination_state=p.get("consignee_state"),
                    destination_pincode=str(p.get("pin", "")),
                    weight_grams=float(p.get("charged_weight", 0)) * 1000 if p.get("charged_weight") else None,
                    payment_mode="COD" if p.get("cod") else "PREPAID",
                    shipping_cost=float(p.get("total_amount", 0)),
                    cod_amount=float(p.get("cod_amount", 0)) if p.get("cod_amount") else None,
                    created_at=created,
                    delivered_at=delivered_at,
                    is_rto=is_rto,
                ))

            page += 1
            if len(packages) < 200:
                break

        return all_shipments

    async def track_awb(self, awb: str) -> dict:
        """Track a single AWB in real-time."""
        headers = self._headers()
        resp = await self._client.get(
            f"{self.BASE_URL}/v1/packages/json/",
            headers=headers,
            params={"waybill": awb},
        )
        resp.raise_for_status()
        return resp.json()


# ─── Xpressbees ─────────────────────────────────────────────────────────────

class XpressbeesProvider(BaseLogisticsProvider):
    """
    Xpressbees API.
    Auth: API token (provided by Xpressbees).
    """
    provider = LogisticsProvider.XPRESSBEES
    BASE_URL = "https://ship.xpressbees.com/api"

    def __init__(self, api_token: str):
        self.api_token = api_token
        self._client = httpx.AsyncClient(timeout=30)

    async def authenticate(self) -> None:
        pass

    def _headers(self) -> dict:
        return {"Authorization": f"Bearer {self.api_token}", "Content-Type": "application/json"}

    async def get_shipments(self, days: int = 30) -> list[Shipment]:
        headers = self._headers()
        date_from = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")

        resp = await self._client.get(
            f"{self.BASE_URL}/shipments",
            headers=headers,
            params={"from_date": date_from, "page_size": 500},
        )
        resp.raise_for_status()
        data = resp.json().get("data", [])

        shipments = []
        for s in data:
            status = _normalise_status(s.get("status", ""), self.provider)
            is_rto = status in (ShipmentStatus.RTO_INITIATED, ShipmentStatus.RTO_DELIVERED)
            created = datetime.fromisoformat(s.get("created_at", datetime.now(timezone.utc).isoformat()))

            shipments.append(Shipment(
                awb=str(s.get("awb_number", "")),
                order_id=str(s.get("order_id", "")),
                provider=self.provider,
                status=status,
                origin_city=s.get("origin_city", ""),
                destination_city=s.get("destination_city", ""),
                destination_state=s.get("destination_state"),
                destination_pincode=str(s.get("destination_pincode", "")),
                weight_grams=float(s.get("weight", 0)),
                payment_mode="COD" if s.get("payment_type") == "COD" else "PREPAID",
                shipping_cost=float(s.get("freight_charges", 0)),
                cod_amount=float(s.get("cod_amount", 0)) if s.get("cod_amount") else None,
                created_at=created,
                delivered_at=None,
                is_rto=is_rto,
            ))
        return shipments


# ─── BlueDart ────────────────────────────────────────────────────────────────

class BlueDartProvider(BaseLogisticsProvider):
    """
    BlueDart API.
    Auth: API key + licence key.
    Docs: https://www.bluedart.com/web-services-api
    """
    provider = LogisticsProvider.BLUEDART
    BASE_URL = "https://api.bluedart.com/servlet/RoutingServlet"
    TRACK_URL = "https://api.bluedart.com/servlet/TrackingServlet"

    def __init__(self, api_token: str, licence_key: str = ""):
        self.api_token = api_token
        self.licence_key = licence_key
        self._client = httpx.AsyncClient(timeout=30)

    async def authenticate(self) -> None:
        pass

    async def get_shipments(self, days: int = 30) -> list[Shipment]:
        """BlueDart doesn't have a bulk shipment list API — shipments come from tracking."""
        # In practice, you'd store AWBs when creating shipments and track them
        # For now, return empty — will be populated via track_awbs
        return []

    async def track_awbs(self, awbs: list[str]) -> list[Shipment]:
        """Track multiple AWBs via BlueDart tracking API."""
        shipments = []
        for awb in awbs:
            resp = await self._client.get(
                self.TRACK_URL,
                params={
                    "handler": "tnt",
                    "action": "cuaborev",
                    "loginid": self.api_token,
                    "awb": awb,
                    "format": "json",
                    "lickey": self.licence_key,
                    "vession": "1.3",
                },
            )
            if resp.status_code != 200:
                continue

            data = resp.json()
            scans = data.get("ShipmentData", [{}])[0].get("Shipment", {})
            status_raw = scans.get("Status", "IN_TRANSIT")
            status = _normalise_status(status_raw, self.provider)

            shipments.append(Shipment(
                awb=awb,
                order_id=scans.get("ReferenceNo", ""),
                provider=self.provider,
                status=status,
                origin_city=scans.get("Origin", ""),
                destination_city=scans.get("Destination", ""),
                destination_pincode=str(scans.get("DestinationPin", "")),
                payment_mode="COD" if scans.get("ProductType") == "COD" else "PREPAID",
                shipping_cost=0,
                created_at=datetime.now(timezone.utc),
                is_rto=status in (ShipmentStatus.RTO_INITIATED, ShipmentStatus.RTO_DELIVERED),
            ))
        return shipments


# ─── Ecom Express ────────────────────────────────────────────────────────────

class EcomExpressProvider(BaseLogisticsProvider):
    """
    Ecom Express API.
    Auth: username + API key.
    """
    provider = LogisticsProvider.ECOM_EXPRESS
    BASE_URL = "https://api.ecomexpress.in/apiv2"

    def __init__(self, username: str, api_token: str):
        self.username = username
        self.api_token = api_token
        self._client = httpx.AsyncClient(timeout=30)

    async def authenticate(self) -> None:
        pass

    async def get_shipments(self, days: int = 30) -> list[Shipment]:
        date_from = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")
        resp = await self._client.get(
            f"{self.BASE_URL}/fetch_order/",
            params={
                "username": self.username,
                "password": self.api_token,
                "from_date": date_from,
                "to_date": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            },
        )
        resp.raise_for_status()
        orders = resp.json() if isinstance(resp.json(), list) else resp.json().get("shipments", [])

        shipments = []
        for o in orders:
            status = _normalise_status(o.get("current_status", ""), self.provider)
            is_rto = status in (ShipmentStatus.RTO_INITIATED, ShipmentStatus.RTO_DELIVERED)

            shipments.append(Shipment(
                awb=str(o.get("awb_number", "")),
                order_id=str(o.get("order_number", "")),
                provider=self.provider,
                status=status,
                origin_city=o.get("pickup_city", ""),
                destination_city=o.get("city", ""),
                destination_state=o.get("state"),
                destination_pincode=str(o.get("pincode", "")),
                weight_grams=float(o.get("actual_weight", 0)) * 1000 if o.get("actual_weight") else None,
                payment_mode="COD" if o.get("payment") == "COD" else "PREPAID",
                shipping_cost=float(o.get("rate", 0)),
                cod_amount=float(o.get("cod_value", 0)) if o.get("cod_value") else None,
                created_at=datetime.fromisoformat(o.get("order_date", datetime.now(timezone.utc).isoformat())),
                is_rto=is_rto,
            ))
        return shipments


# ─── DTDC ────────────────────────────────────────────────────────────────────

class DTDCProvider(BaseLogisticsProvider):
    """
    DTDC API.
    Auth: API key + customer code.
    """
    provider = LogisticsProvider.DTDC
    BASE_URL = "https://api.dtdc.com/dtdc-api"

    def __init__(self, api_token: str, customer_code: str = ""):
        self.api_token = api_token
        self.customer_code = customer_code
        self._client = httpx.AsyncClient(timeout=30)

    async def authenticate(self) -> None:
        pass

    def _headers(self) -> dict:
        return {"X-API-KEY": self.api_token, "Content-Type": "application/json"}

    async def get_shipments(self, days: int = 30) -> list[Shipment]:
        headers = self._headers()
        date_from = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")

        resp = await self._client.post(
            f"{self.BASE_URL}/shipment/list",
            headers=headers,
            json={
                "customerCode": self.customer_code,
                "fromDate": date_from,
                "toDate": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
            },
        )
        resp.raise_for_status()
        data = resp.json().get("data", [])

        shipments = []
        for s in data:
            status = _normalise_status(s.get("status", ""), self.provider)
            is_rto = status in (ShipmentStatus.RTO_INITIATED, ShipmentStatus.RTO_DELIVERED)

            shipments.append(Shipment(
                awb=str(s.get("referenceNo", "")),
                order_id=str(s.get("orderRefNo", "")),
                provider=self.provider,
                status=status,
                origin_city=s.get("originCity", ""),
                destination_city=s.get("destCity", ""),
                destination_state=s.get("destState"),
                destination_pincode=str(s.get("destPincode", "")),
                weight_grams=float(s.get("actualWeight", 0)) * 1000 if s.get("actualWeight") else None,
                payment_mode="COD" if s.get("productType") == "COD" else "PREPAID",
                shipping_cost=float(s.get("totalCharge", 0)),
                cod_amount=float(s.get("codAmount", 0)) if s.get("codAmount") else None,
                created_at=datetime.fromisoformat(s.get("bookingDate", datetime.now(timezone.utc).isoformat())),
                is_rto=is_rto,
            ))
        return shipments


# ─── Shadowfax ───────────────────────────────────────────────────────────────

class ShadowfaxProvider(BaseLogisticsProvider):
    """
    Shadowfax API.
    Auth: API token.
    Used mainly for hyperlocal / same-day delivery.
    """
    provider = LogisticsProvider.SHADOWFAX
    BASE_URL = "https://api.shadowfax.in/v2"

    def __init__(self, api_token: str):
        self.api_token = api_token
        self._client = httpx.AsyncClient(timeout=30)

    async def authenticate(self) -> None:
        pass

    def _headers(self) -> dict:
        return {"Authorization": f"Token {self.api_token}", "Content-Type": "application/json"}

    async def get_shipments(self, days: int = 30) -> list[Shipment]:
        headers = self._headers()
        date_from = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%d")

        resp = await self._client.get(
            f"{self.BASE_URL}/orders/",
            headers=headers,
            params={"created_after": date_from, "page_size": 500},
        )
        resp.raise_for_status()
        orders = resp.json().get("results", [])

        shipments = []
        for o in orders:
            status = _normalise_status(o.get("status", ""), self.provider)
            is_rto = status in (ShipmentStatus.RTO_INITIATED, ShipmentStatus.RTO_DELIVERED)

            shipments.append(Shipment(
                awb=str(o.get("sf_order_id", "")),
                order_id=str(o.get("client_order_id", "")),
                provider=self.provider,
                status=status,
                origin_city=o.get("pickup_address", {}).get("city", ""),
                destination_city=o.get("drop_address", {}).get("city", ""),
                destination_state=o.get("drop_address", {}).get("state"),
                destination_pincode=str(o.get("drop_address", {}).get("pincode", "")),
                weight_grams=float(o.get("weight", 0)),
                payment_mode="COD" if o.get("is_cod") else "PREPAID",
                shipping_cost=float(o.get("delivery_charge", 0)),
                cod_amount=float(o.get("cod_amount", 0)) if o.get("cod_amount") else None,
                created_at=datetime.fromisoformat(o.get("created_at", datetime.now(timezone.utc).isoformat())),
                is_rto=is_rto,
            ))
        return shipments


def get_provider(
    provider: LogisticsProvider,
    api_token: str | None = None,
    email: str | None = None,
    password: str | None = None,
    username: str | None = None,
    licence_key: str | None = None,
    customer_code: str | None = None,
) -> BaseLogisticsProvider:
    """Factory to instantiate the right provider client."""
    match provider:
        case LogisticsProvider.SHIPROCKET:
            if not email or not password:
                raise ValueError("Shiprocket requires email and password")
            return ShiprocketProvider(email, password)
        case LogisticsProvider.DELHIVERY:
            if not api_token:
                raise ValueError("Delhivery requires api_token")
            return DelhiveryProvider(api_token)
        case LogisticsProvider.XPRESSBEES:
            if not api_token:
                raise ValueError("Xpressbees requires api_token")
            return XpressbeesProvider(api_token)
        case LogisticsProvider.BLUEDART:
            if not api_token:
                raise ValueError("BlueDart requires api_token")
            return BlueDartProvider(api_token, licence_key or "")
        case LogisticsProvider.ECOM_EXPRESS:
            if not username or not api_token:
                raise ValueError("Ecom Express requires username and api_token")
            return EcomExpressProvider(username, api_token)
        case LogisticsProvider.DTDC:
            if not api_token:
                raise ValueError("DTDC requires api_token")
            return DTDCProvider(api_token, customer_code or "")
        case LogisticsProvider.SHADOWFAX:
            if not api_token:
                raise ValueError("Shadowfax requires api_token")
            return ShadowfaxProvider(api_token)
        case _:
            raise ValueError(f"Unknown provider: {provider}")
