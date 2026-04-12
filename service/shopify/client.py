"""
Shopify Admin API client.
Auth: OAuth 2.0 — permanent access token after install.
API version: 2024-01
Scopes: read_orders, read_products, read_customers, read_analytics
"""

import hashlib
import hmac
import httpx
from datetime import datetime, timedelta, timezone
from collections import Counter, defaultdict
from typing import Optional

from service.config import get_settings
from service.shopify.models import (
    ShopifyOrderSummary,
    ShopifyTopSKU,
    ShopifyCityBreakdown,
    ShopifyWeeklyTrend,
    ShopifyDailyTrend,
    ShopifyProduct,
    ShopifyCustomerSummary,
    ShopifyInsight,
)

API_VERSION = "2024-01"


class ShopifyClient:
    """Client for Shopify Admin REST API."""

    def __init__(self, shop_domain: str, access_token: str):
        self.shop_domain = shop_domain
        self.access_token = access_token
        self.base_url = f"https://{shop_domain}/admin/api/{API_VERSION}"
        self._client = httpx.AsyncClient(timeout=30)

    async def close(self):
        await self._client.aclose()

    def _headers(self) -> dict:
        return {
            "X-Shopify-Access-Token": self.access_token,
            "Content-Type": "application/json",
        }

    # ─── OAuth Helpers ───────────────────────────────────────────────────

    @staticmethod
    def get_install_url(shop_domain: str, redirect_uri: str) -> str:
        """Generate the OAuth install URL for a Shopify store."""
        settings = get_settings()
        scopes = "read_orders,read_products,read_customers,read_analytics"
        return (
            f"https://{shop_domain}/admin/oauth/authorize"
            f"?client_id={settings.shopify_client_id}"
            f"&scope={scopes}"
            f"&redirect_uri={redirect_uri}"
        )

    @staticmethod
    async def exchange_code(shop_domain: str, code: str) -> str:
        """Exchange OAuth code for permanent access token."""
        settings = get_settings()
        async with httpx.AsyncClient(timeout=30) as client:
            resp = await client.post(
                f"https://{shop_domain}/admin/oauth/access_token",
                json={
                    "client_id": settings.shopify_client_id,
                    "client_secret": settings.shopify_client_secret,
                    "code": code,
                },
            )
            resp.raise_for_status()
            return resp.json()["access_token"]

    @staticmethod
    def verify_webhook(data: bytes, hmac_header: str) -> bool:
        """Verify Shopify webhook HMAC signature."""
        settings = get_settings()
        digest = hmac.new(
            settings.shopify_client_secret.encode("utf-8"),
            data,
            hashlib.sha256,
        ).hexdigest()
        return hmac.compare_digest(digest, hmac_header)

    # ─── Orders ──────────────────────────────────────────────────────────

    async def _fetch_all_orders(
        self, days: int = 30, status: str = "any"
    ) -> list[dict]:
        """Fetch all orders with pagination. Shopify max 250 per page."""
        created_at_min = (datetime.now(timezone.utc) - timedelta(days=days)).isoformat() + "Z"
        all_orders = []
        params = {
            "created_at_min": created_at_min,
            "status": status,
            "limit": 250,
            "fields": (
                "id,order_number,created_at,total_price,subtotal_price,"
                "total_discounts,total_refunds,financial_status,"
                "fulfillment_status,gateway,payment_gateway_names,"
                "line_items,shipping_address,refunds,cancelled_at,"
                "tags,customer"
            ),
        }

        url = f"{self.base_url}/orders.json"
        while url:
            resp = await self._client.get(url, headers=self._headers(), params=params)
            resp.raise_for_status()
            data = resp.json()
            orders = data.get("orders", [])
            all_orders.extend(orders)

            # Pagination via Link header
            link = resp.headers.get("Link", "")
            url = None
            params = None  # params are in the next URL already
            if 'rel="next"' in link:
                for part in link.split(","):
                    if 'rel="next"' in part:
                        url = part.split("<")[1].split(">")[0]
                        break

        return all_orders

    async def get_order_summary(
        self, days: int = 30, previous_days: Optional[int] = None
    ) -> ShopifyOrderSummary:
        """Compute order summary with COD/prepaid split, returns, cancellations."""
        orders = await self._fetch_all_orders(days)

        total_revenue = 0.0
        total_refunds = 0.0
        prepaid_orders = 0
        cod_orders = 0
        prepaid_revenue = 0.0
        cod_revenue = 0.0
        returned_orders = 0
        cancelled_orders = 0
        valid_orders = []

        for o in orders:
            price = float(o.get("total_price", 0))

            # Cancelled
            if o.get("cancelled_at"):
                cancelled_orders += 1
                continue

            valid_orders.append(o)
            total_revenue += price

            # Refunds
            for refund in o.get("refunds", []):
                for txn in refund.get("transactions", []):
                    total_refunds += float(txn.get("amount", 0))
                # If refund has restock, count as return
                for item in refund.get("refund_line_items", []):
                    if item.get("restock_type") in ("return", "cancel"):
                        returned_orders += 1
                        break

            # COD vs Prepaid detection
            gateways = o.get("payment_gateway_names", [])
            gateway_str = " ".join(gateways).lower()
            is_cod = any(
                kw in gateway_str
                for kw in ["cod", "cash on delivery", "cash_on_delivery", "manual"]
            )

            if is_cod:
                cod_orders += 1
                cod_revenue += price
            else:
                prepaid_orders += 1
                prepaid_revenue += price

        total = len(valid_orders)
        aov = round(total_revenue / total, 2) if total > 0 else 0

        # Previous period comparison
        prev_revenue = None
        growth_pct = None
        if previous_days:
            prev_orders = await self._fetch_all_orders(previous_days)
            prev_revenue = sum(
                float(o.get("total_price", 0))
                for o in prev_orders
                if not o.get("cancelled_at")
            )
            if prev_revenue > 0:
                growth_pct = round(
                    ((total_revenue - prev_revenue) / prev_revenue) * 100, 1
                )

        return ShopifyOrderSummary(
            total_orders=total,
            total_revenue=round(total_revenue, 2),
            avg_order_value=aov,
            total_refunds=round(total_refunds, 2),
            net_revenue=round(total_revenue - total_refunds, 2),
            prepaid_orders=prepaid_orders,
            cod_orders=cod_orders,
            prepaid_revenue=round(prepaid_revenue, 2),
            cod_revenue=round(cod_revenue, 2),
            prepaid_pct=round((prepaid_orders / total) * 100, 1) if total > 0 else 0,
            returned_orders=returned_orders,
            return_rate=round((returned_orders / total) * 100, 1) if total > 0 else 0,
            cancelled_orders=cancelled_orders,
            previous_period_revenue=round(prev_revenue, 2) if prev_revenue else None,
            revenue_growth_pct=growth_pct,
        )

    async def get_top_skus(self, days: int = 30, limit: int = 20) -> list[ShopifyTopSKU]:
        """Get top-selling SKUs by revenue."""
        orders = await self._fetch_all_orders(days)

        sku_data: dict[str, dict] = {}
        sku_returns: Counter = Counter()

        for o in orders:
            if o.get("cancelled_at"):
                continue

            for item in o.get("line_items", []):
                sku = item.get("sku", "") or str(item.get("variant_id", ""))
                if not sku:
                    continue

                if sku not in sku_data:
                    sku_data[sku] = {
                        "product_id": str(item.get("product_id", "")),
                        "product_title": item.get("title", ""),
                        "variant_title": item.get("variant_title"),
                        "sku": sku,
                        "units": 0,
                        "revenue": 0.0,
                    }

                qty = int(item.get("quantity", 1))
                price = float(item.get("price", 0)) * qty
                sku_data[sku]["units"] += qty
                sku_data[sku]["revenue"] += price

            # Count returns per SKU
            for refund in o.get("refunds", []):
                for item in refund.get("refund_line_items", []):
                    li = item.get("line_item", {})
                    rsku = li.get("sku", "") or str(li.get("variant_id", ""))
                    if rsku:
                        sku_returns[rsku] += int(item.get("quantity", 1))

        # Build sorted list
        skus = []
        for sku, data in sku_data.items():
            units = data["units"]
            returns = sku_returns.get(sku, 0)
            skus.append(
                ShopifyTopSKU(
                    product_id=data["product_id"],
                    product_title=data["product_title"],
                    variant_title=data["variant_title"],
                    sku=sku,
                    units_sold=units,
                    revenue=round(data["revenue"], 2),
                    avg_price=round(data["revenue"] / units, 2) if units > 0 else 0,
                    return_count=returns,
                    return_rate=round((returns / units) * 100, 1) if units > 0 else 0,
                )
            )

        return sorted(skus, key=lambda s: s.revenue, reverse=True)[:limit]

    async def get_city_breakdown(
        self, days: int = 30
    ) -> list[ShopifyCityBreakdown]:
        """Get orders grouped by shipping city."""
        orders = await self._fetch_all_orders(days)

        city_data: dict[str, dict] = {}
        for o in orders:
            if o.get("cancelled_at"):
                continue

            addr = o.get("shipping_address") or {}
            city = (addr.get("city") or "Unknown").strip().title()
            state = (addr.get("province") or "").strip()
            price = float(o.get("total_price", 0))

            gateways = " ".join(o.get("payment_gateway_names", [])).lower()
            is_cod = any(
                kw in gateways
                for kw in ["cod", "cash on delivery", "cash_on_delivery", "manual"]
            )

            if city not in city_data:
                city_data[city] = {
                    "state": state,
                    "orders": 0,
                    "revenue": 0.0,
                    "cod": 0,
                    "prepaid": 0,
                }

            city_data[city]["orders"] += 1
            city_data[city]["revenue"] += price
            if is_cod:
                city_data[city]["cod"] += 1
            else:
                city_data[city]["prepaid"] += 1

        results = []
        for city, d in city_data.items():
            total = d["orders"]
            results.append(
                ShopifyCityBreakdown(
                    city=city,
                    state=d["state"],
                    orders=total,
                    revenue=round(d["revenue"], 2),
                    cod_orders=d["cod"],
                    prepaid_orders=d["prepaid"],
                    cod_pct=round((d["cod"] / total) * 100, 1) if total > 0 else 0,
                )
            )

        return sorted(results, key=lambda c: c.revenue, reverse=True)

    async def get_weekly_trends(self, days: int = 30) -> list[ShopifyWeeklyTrend]:
        """Get weekly revenue and order trends."""
        orders = await self._fetch_all_orders(days)

        weeks: dict[str, dict] = {}
        for o in orders:
            if o.get("cancelled_at"):
                continue
            created = datetime.fromisoformat(
                o["created_at"].replace("Z", "+00:00")
            )
            # Week start = Monday
            week_start = (created - timedelta(days=created.weekday())).strftime(
                "%Y-%m-%d"
            )
            if week_start not in weeks:
                weeks[week_start] = {"orders": 0, "revenue": 0.0}
            weeks[week_start]["orders"] += 1
            weeks[week_start]["revenue"] += float(o.get("total_price", 0))

        return [
            ShopifyWeeklyTrend(
                week_start=ws,
                orders=d["orders"],
                revenue=round(d["revenue"], 2),
                avg_order_value=round(d["revenue"] / d["orders"], 2)
                if d["orders"] > 0
                else 0,
            )
            for ws, d in sorted(weeks.items())
        ]

    async def get_daily_trends(self, days: int = 30) -> list[ShopifyDailyTrend]:
        """Get daily revenue and order trends."""
        orders = await self._fetch_all_orders(days)

        daily: dict[str, dict] = {}
        for o in orders:
            if o.get("cancelled_at"):
                continue
            created = datetime.fromisoformat(
                o["created_at"].replace("Z", "+00:00")
            )
            day_str = created.strftime("%Y-%m-%d")
            if day_str not in daily:
                daily[day_str] = {"orders": 0, "revenue": 0.0}
            daily[day_str]["orders"] += 1
            daily[day_str]["revenue"] += float(o.get("total_price", 0))

        return [
            ShopifyDailyTrend(
                date=d,
                orders=data["orders"],
                revenue=round(data["revenue"], 2),
            )
            for d, data in sorted(daily.items())
        ]

    # ─── Products ────────────────────────────────────────────────────────

    async def get_products(self, limit: int = 50) -> list[ShopifyProduct]:
        """Fetch product catalog."""
        resp = await self._client.get(
            f"{self.base_url}/products.json",
            headers=self._headers(),
            params={
                "limit": min(limit, 250),
                "fields": "id,title,status,variants,created_at,tags",
            },
        )
        resp.raise_for_status()
        products_raw = resp.json().get("products", [])

        products = []
        for p in products_raw:
            variants = p.get("variants", [])
            total_inv = sum(int(v.get("inventory_quantity", 0)) for v in variants)
            prices = [float(v.get("price", 0)) for v in variants if v.get("price")]
            price_range = ""
            if prices:
                lo, hi = min(prices), max(prices)
                price_range = f"₹{lo:,.0f}" if lo == hi else f"₹{lo:,.0f} - ₹{hi:,.0f}"

            products.append(
                ShopifyProduct(
                    product_id=str(p["id"]),
                    title=p.get("title", ""),
                    status=p.get("status", "active"),
                    variants_count=len(variants),
                    total_inventory=total_inv,
                    price_range=price_range,
                    created_at=p.get("created_at", datetime.now(timezone.utc).isoformat()),
                    tags=[t.strip() for t in p.get("tags", "").split(",") if t.strip()],
                )
            )

        return products

    # ─── Customers ───────────────────────────────────────────────────────

    async def get_customer_summary(self, days: int = 30) -> ShopifyCustomerSummary:
        """Customer metrics: new vs returning, repeat rate, LTV."""
        orders = await self._fetch_all_orders(days)

        customer_orders: dict[str, list] = defaultdict(list)
        city_counter: Counter = Counter()

        for o in orders:
            if o.get("cancelled_at"):
                continue
            customer = o.get("customer", {})
            cust_id = str(customer.get("id", "unknown"))
            customer_orders[cust_id].append(float(o.get("total_price", 0)))

            addr = o.get("shipping_address") or {}
            city = (addr.get("city") or "").strip().title()
            if city:
                city_counter[city] += 1

        total_customers = len(customer_orders)
        new_customers = sum(
            1 for orders_list in customer_orders.values() if len(orders_list) == 1
        )
        returning = total_customers - new_customers

        # Average LTV (sum of all orders / unique customers)
        all_revenue = sum(
            sum(orders_list) for orders_list in customer_orders.values()
        )
        avg_ltv = round(all_revenue / total_customers, 2) if total_customers > 0 else 0

        top_cities = [
            {"city": city, "customers": count}
            for city, count in city_counter.most_common(10)
        ]

        return ShopifyCustomerSummary(
            total_customers=total_customers,
            new_customers=new_customers,
            returning_customers=returning,
            repeat_rate=round((returning / total_customers) * 100, 1)
            if total_customers > 0
            else 0,
            avg_lifetime_value=avg_ltv,
            top_cities=top_cities,
        )

    # ─── Full Insight ────────────────────────────────────────────────────

    async def get_full_insight(self, days: int = 30) -> ShopifyInsight:
        """Full Shopify snapshot: orders + SKUs + cities + trends + customers."""
        # Could parallelize these, but they all fetch orders internally
        # and the cache will handle repeated calls.
        order_summary = await self.get_order_summary(days, previous_days=days)
        top_skus = await self.get_top_skus(days)
        city_breakdown = await self.get_city_breakdown(days)
        weekly_trends = await self.get_weekly_trends(days)
        customer_summary = await self.get_customer_summary(days)
        products = await self.get_products()

        active_products = sum(1 for p in products if p.status == "active")

        return ShopifyInsight(
            shop_domain=self.shop_domain,
            period_days=days,
            order_summary=order_summary,
            top_skus=top_skus,
            city_breakdown=city_breakdown,
            weekly_trends=weekly_trends,
            customer_summary=customer_summary,
            products_count=len(products),
            active_products=active_products,
        )

    # ─── Webhook Registration ────────────────────────────────────────────

    async def register_order_webhook(self, callback_url: str) -> dict:
        """Register a webhook for new orders (used to invalidate cache)."""
        resp = await self._client.post(
            f"{self.base_url}/webhooks.json",
            headers=self._headers(),
            json={
                "webhook": {
                    "topic": "orders/create",
                    "address": callback_url,
                    "format": "json",
                }
            },
        )
        resp.raise_for_status()
        return resp.json()
