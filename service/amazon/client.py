import httpx
from datetime import datetime, timedelta, timezone
from service.config import get_settings
from service.amazon.models import (
    AmazonOrderSummary,
    AmazonProduct,
    AmazonAdCampaign,
    AmazonAccountInsight,
    AmazonSalesMetric,
)

# Amazon SP-API endpoints for India
SP_API_BASE = "https://sellingpartnerapi-fe.amazon.com"
ADS_API_BASE = "https://advertising-api-fe.amazon.com"
TOKEN_URL = "https://api.amazon.com/auth/o2/token"


class AmazonClient:
    """Client for Amazon SP-API (Seller) and Amazon Ads API."""

    def __init__(self, refresh_token: str, seller_id: str, marketplace_id: str = "A21TJRUUN4KGV"):
        self.refresh_token = refresh_token
        self.seller_id = seller_id
        self.marketplace_id = marketplace_id
        self._access_token: str | None = None
        self._client = httpx.AsyncClient(timeout=30)

    async def close(self):
        await self._client.aclose()

    async def _get_access_token(self) -> str:
        """Get or refresh LWA (Login with Amazon) access token."""
        if self._access_token:
            return self._access_token
        settings = get_settings()
        resp = await self._client.post(
            TOKEN_URL,
            data={
                "grant_type": "refresh_token",
                "refresh_token": self.refresh_token,
                "client_id": settings.amazon_client_id,
                "client_secret": settings.amazon_client_secret,
            },
        )
        resp.raise_for_status()
        self._access_token = resp.json()["access_token"]
        return self._access_token

    async def _sp_headers(self) -> dict:
        token = await self._get_access_token()
        return {
            "x-amz-access-token": token,
            "Content-Type": "application/json",
        }

    async def get_orders(self, days: int = 30) -> AmazonOrderSummary:
        """Fetch orders from SP-API Orders endpoint."""
        headers = await self._sp_headers()
        created_after = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat() + "Z"

        all_orders = []
        next_token = None

        while True:
            params = {
                "MarketplaceIds": self.marketplace_id,
                "CreatedAfter": created_after,
                "OrderStatuses": "Shipped,Unshipped,PartiallyShipped,Canceled,Unfulfillable",
            }
            if next_token:
                params["NextToken"] = next_token

            resp = await self._client.get(
                f"{SP_API_BASE}/orders/v0/orders",
                headers=headers,
                params=params,
            )
            resp.raise_for_status()
            data = resp.json().get("payload", {})
            orders = data.get("Orders", [])
            all_orders.extend(orders)

            next_token = data.get("NextToken")
            if not next_token:
                break

        # Aggregate
        total_revenue = 0.0
        units_sold = 0
        cancelled = 0
        returned = 0

        for order in all_orders:
            status = order.get("OrderStatus", "")
            amount = float(order.get("OrderTotal", {}).get("Amount", 0))
            num_items = int(order.get("NumberOfItemsShipped", 0))

            if status == "Canceled":
                cancelled += 1
            elif status in ("Shipped", "PartiallyShipped"):
                total_revenue += amount
                units_sold += num_items

        total_orders = len(all_orders) - cancelled
        return AmazonOrderSummary(
            total_orders=total_orders,
            total_revenue=round(total_revenue, 2),
            units_sold=units_sold,
            avg_order_value=round(total_revenue / total_orders, 2) if total_orders > 0 else 0,
            cancelled_orders=cancelled,
            returned_orders=returned,
            return_rate=0,  # Returns come from a separate report
        )

    async def get_inventory(self) -> list[AmazonProduct]:
        """Fetch active product listings."""
        headers = await self._sp_headers()
        resp = await self._client.get(
            f"{SP_API_BASE}/listings/2021-08-01/items",
            headers=headers,
            params={
                "sellerId": self.seller_id,
                "marketplaceIds": self.marketplace_id,
                "pageSize": 50,
            },
        )
        resp.raise_for_status()
        items = resp.json().get("items", [])

        products = []
        for item in items:
            summaries = item.get("summaries", [{}])
            summary = summaries[0] if summaries else {}
            fulfillment = item.get("fulfillmentAvailability", [{}])
            qty = fulfillment[0].get("quantity", 0) if fulfillment else 0

            products.append(
                AmazonProduct(
                    asin=item.get("asin", ""),
                    sku=item.get("sku", ""),
                    title=summary.get("itemName", ""),
                    price=float(summary.get("mainImage", {}).get("price", {}).get("amount", 0)),
                    quantity_available=qty,
                    fulfillment_channel=summary.get("fulfillmentChannel", "MFN"),
                    status=summary.get("status", "ACTIVE"),
                )
            )
        return products

    async def get_ad_campaigns(self, days: int = 30) -> list[AmazonAdCampaign]:
        """Fetch Sponsored Products campaign performance from Amazon Ads API."""
        token = await self._get_access_token()
        headers = {
            "Authorization": f"Bearer {token}",
            "Amazon-Advertising-API-ClientId": get_settings().amazon_client_id,
            "Amazon-Advertising-API-Scope": self.seller_id,
            "Content-Type": "application/json",
        }

        # Get SP campaigns
        resp = await self._client.post(
            f"{ADS_API_BASE}/sp/campaigns/list",
            headers=headers,
            json={"stateFilter": {"include": ["ENABLED", "PAUSED"]}},
        )
        resp.raise_for_status()
        campaigns_raw = resp.json().get("campaigns", [])

        campaigns = []
        for c in campaigns_raw:
            spend = float(c.get("spend", 0))
            sales = float(c.get("sales", 0))
            campaigns.append(
                AmazonAdCampaign(
                    campaign_id=str(c.get("campaignId", "")),
                    campaign_name=c.get("name", ""),
                    campaign_type="SP",
                    state=c.get("state", "ENABLED"),
                    daily_budget=float(c.get("budget", {}).get("budget", 0)),
                    spend=spend,
                    sales=sales,
                    acos=round((spend / sales) * 100, 2) if sales > 0 else 0,
                    roas=round(sales / spend, 2) if spend > 0 else 0,
                    impressions=int(c.get("impressions", 0)),
                    clicks=int(c.get("clicks", 0)),
                    orders=int(c.get("unitsSold", 0)),
                )
            )
        return campaigns

    async def get_account_insights(self, days: int = 30) -> AmazonAccountInsight:
        """Full account snapshot: orders + products + ads."""
        order_summary = await self.get_orders(days)
        products = await self.get_inventory()
        ad_campaigns = await self.get_ad_campaigns(days)

        total_ad_spend = sum(c.spend for c in ad_campaigns)
        total_ad_sales = sum(c.sales for c in ad_campaigns)
        total_revenue = order_summary.total_revenue

        return AmazonAccountInsight(
            seller_id=self.seller_id,
            marketplace="Amazon.in",
            order_summary=order_summary,
            top_products=products[:10],
            ad_campaigns=ad_campaigns,
            total_ad_spend=round(total_ad_spend, 2),
            total_ad_sales=round(total_ad_sales, 2),
            blended_acos=round((total_ad_spend / total_ad_sales) * 100, 2)
            if total_ad_sales > 0
            else 0,
            blended_tacos=round((total_ad_spend / total_revenue) * 100, 2)
            if total_revenue > 0
            else 0,
        )
