import httpx
from datetime import datetime, timedelta, timezone
from collections import Counter
from service.flipkart.models import (
    FlipkartTokenResponse,
    FlipkartOrder,
    FlipkartOrderSummary,
    FlipkartListing,
    FlipkartAdCampaign,
    FlipkartAccountInsight,
)

# Flipkart Seller API
SELLER_API_BASE = "https://seller.flipkart.com/napi"
ADS_API_BASE = "https://advertising.flipkart.com/api/v1"
TOKEN_URL = "https://seller.flipkart.com/napi/client/token"


class FlipkartClient:
    """Client for Flipkart Seller API and Flipkart Ads API."""

    def __init__(self, client_id: str, client_secret: str):
        self.client_id = client_id
        self.client_secret = client_secret
        self._access_token: str | None = None
        self._client = httpx.AsyncClient(timeout=30)

    async def close(self):
        await self._client.aclose()

    async def _get_access_token(self) -> str:
        """Get access token using client credentials."""
        if self._access_token:
            return self._access_token
        resp = await self._client.get(
            TOKEN_URL,
            auth=(self.client_id, self.client_secret),
        )
        resp.raise_for_status()
        data = resp.json()
        self._access_token = data["access_token"]
        return self._access_token

    async def _auth_headers(self) -> dict:
        token = await self._get_access_token()
        return {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}

    async def get_orders(self, days: int = 30) -> tuple[list[FlipkartOrder], FlipkartOrderSummary]:
        """Fetch orders and compute summary."""
        headers = await self._auth_headers()
        created_after = (datetime.now(timezone.utc) - timedelta(days=days)).strftime("%Y-%m-%dT00:00:00Z")

        all_orders: list[FlipkartOrder] = []
        next_url = f"{SELLER_API_BASE}/seller/orders/search"

        # Flipkart uses cursor-based pagination
        body = {
            "filter": {
                "type": "preDispatch",
                "states": ["APPROVED", "PACKED", "READY_TO_DISPATCH"],
                "orderDate": {"fromDate": created_after},
            },
        }

        resp = await self._client.post(next_url, headers=headers, json=body)
        resp.raise_for_status()
        data = resp.json()

        for item in data.get("orderItems", []):
            all_orders.append(
                FlipkartOrder(
                    order_id=item.get("orderId", ""),
                    order_date=item.get("orderDate", datetime.now(timezone.utc).isoformat()),
                    status=item.get("status", "APPROVED"),
                    sku=item.get("sku", ""),
                    product_title=item.get("title", ""),
                    quantity=int(item.get("quantity", 1)),
                    selling_price=float(item.get("sellingPrice", 0)),
                    shipping_city=item.get("shippingCity"),
                    shipping_state=item.get("shippingState"),
                    fulfilment_type=item.get("fulfilmentType", "NON_FA"),
                )
            )

        # Also get post-dispatch orders (shipped, delivered, returned, cancelled)
        for state_group in [
            ["SHIPPED", "DELIVERED"],
            ["CANCELLED", "RETURN_REQUESTED", "RETURNED"],
        ]:
            body_post = {
                "filter": {
                    "type": "postDispatch",
                    "states": state_group,
                    "orderDate": {"fromDate": created_after},
                },
            }
            resp2 = await self._client.post(next_url, headers=headers, json=body_post)
            if resp2.status_code == 200:
                for item in resp2.json().get("orderItems", []):
                    all_orders.append(
                        FlipkartOrder(
                            order_id=item.get("orderId", ""),
                            order_date=item.get("orderDate", datetime.now(timezone.utc).isoformat()),
                            status=item.get("status", ""),
                            sku=item.get("sku", ""),
                            product_title=item.get("title", ""),
                            quantity=int(item.get("quantity", 1)),
                            selling_price=float(item.get("sellingPrice", 0)),
                            shipping_city=item.get("shippingCity"),
                            shipping_state=item.get("shippingState"),
                            fulfilment_type=item.get("fulfilmentType", "NON_FA"),
                        )
                    )

        # Compute summary
        total_revenue = 0.0
        units = 0
        cancelled = 0
        returned = 0
        delivered = 0
        city_counter: Counter = Counter()

        for o in all_orders:
            if o.status in ("CANCELLED",):
                cancelled += 1
            elif o.status in ("RETURN_REQUESTED", "RETURNED"):
                returned += 1
            elif o.status == "DELIVERED":
                delivered += 1
                total_revenue += o.selling_price * o.quantity
                units += o.quantity
            else:
                total_revenue += o.selling_price * o.quantity
                units += o.quantity

            if o.shipping_city:
                city_counter[o.shipping_city] += 1

        total_orders = len(all_orders) - cancelled
        top_cities = [
            {"city": city, "orders": count}
            for city, count in city_counter.most_common(10)
        ]

        summary = FlipkartOrderSummary(
            total_orders=total_orders,
            total_revenue=round(total_revenue, 2),
            units_sold=units,
            avg_order_value=round(total_revenue / total_orders, 2) if total_orders > 0 else 0,
            cancelled_orders=cancelled,
            returned_orders=returned,
            return_rate=round((returned / total_orders) * 100, 2) if total_orders > 0 else 0,
            delivered_orders=delivered,
            delivery_rate=round((delivered / total_orders) * 100, 2) if total_orders > 0 else 0,
            top_cities=top_cities,
        )

        return all_orders, summary

    async def get_listings(self) -> list[FlipkartListing]:
        """Fetch product listings."""
        headers = await self._auth_headers()
        resp = await self._client.get(
            f"{SELLER_API_BASE}/seller/listings",
            headers=headers,
        )
        resp.raise_for_status()
        items = resp.json().get("listings", [])

        return [
            FlipkartListing(
                listing_id=item.get("listingId", ""),
                sku=item.get("sku", ""),
                product_title=item.get("title", ""),
                mrp=float(item.get("mrp", 0)),
                selling_price=float(item.get("sellingPrice", 0)),
                stock=int(item.get("stock", 0)),
                fulfillment_type=item.get("fulfillmentType", "NON_FA"),
                state=item.get("state", "ACTIVE"),
            )
            for item in items
        ]

    async def get_ad_campaigns(self) -> list[FlipkartAdCampaign]:
        """Fetch Flipkart PLA/PCA ad campaigns (Flipkart Ads API)."""
        headers = await self._auth_headers()
        resp = await self._client.get(
            f"{ADS_API_BASE}/campaigns",
            headers=headers,
        )
        if resp.status_code != 200:
            return []  # Ads API may not be enabled for all sellers

        campaigns_raw = resp.json().get("campaigns", [])
        campaigns = []
        for c in campaigns_raw:
            spend = float(c.get("spend", 0))
            revenue = float(c.get("revenue", 0))
            campaigns.append(
                FlipkartAdCampaign(
                    campaign_id=str(c.get("campaignId", "")),
                    campaign_name=c.get("campaignName", ""),
                    campaign_type=c.get("campaignType", "PLA"),
                    status=c.get("status", "ACTIVE"),
                    daily_budget=float(c.get("dailyBudget", 0)),
                    spend=spend,
                    revenue=revenue,
                    roas=round(revenue / spend, 2) if spend > 0 else 0,
                    impressions=int(c.get("impressions", 0)),
                    clicks=int(c.get("clicks", 0)),
                    orders=int(c.get("orders", 0)),
                )
            )
        return campaigns

    async def get_account_insights(self, days: int = 30) -> FlipkartAccountInsight:
        """Full Flipkart account snapshot."""
        _, order_summary = await self.get_orders(days)
        listings = await self.get_listings()
        ad_campaigns = await self.get_ad_campaigns()

        active = [l for l in listings if l.state == "ACTIVE"]
        oos = [l for l in active if l.stock == 0]

        total_ad_spend = sum(c.spend for c in ad_campaigns)
        total_ad_revenue = sum(c.revenue for c in ad_campaigns)

        return FlipkartAccountInsight(
            order_summary=order_summary,
            active_listings=len(active),
            out_of_stock_listings=len(oos),
            top_listings=active[:10],
            ad_campaigns=ad_campaigns,
            total_ad_spend=round(total_ad_spend, 2),
            total_ad_revenue=round(total_ad_revenue, 2),
            blended_roas=round(total_ad_revenue / total_ad_spend, 2)
            if total_ad_spend > 0
            else 0,
        )
