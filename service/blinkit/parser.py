import pandas as pd
import io
from service.blinkit.models import (
    BlinkitProduct,
    BlinkitAdMetric,
    BlinkitCityBreakdown,
    BlinkitInsight,
)

# Blinkit brand portal CSV column mapping
# Export from brands.blinkit.com → Reports → Download CSV
BLINKIT_SALES_COLUMN_MAP = {
    "Product Name": "product_name",
    "product_name": "product_name",
    "Item Name": "product_name",
    "SKU ID": "sku_id",
    "sku_id": "sku_id",
    "SKU": "sku_id",
    "Product ID": "sku_id",
    "Category": "category",
    "category": "category",
    "Sub Category": "category",
    "MRP": "mrp",
    "mrp": "mrp",
    "Selling Price": "selling_price",
    "selling_price": "selling_price",
    "SP": "selling_price",
    "Price": "selling_price",
    "Units Sold": "units_sold",
    "units_sold": "units_sold",
    "Quantity Sold": "units_sold",
    "Qty Sold": "units_sold",
    "Qty": "units_sold",
    "Revenue": "revenue",
    "revenue": "revenue",
    "Total Revenue": "revenue",
    "GMV": "revenue",
    "Gross Revenue": "revenue",
    "Returns": "returns",
    "returns": "returns",
    "Return Quantity": "returns",
    "Return Units": "returns",
    "City": "city",
    "city": "city",
    "Warehouse City": "city",
    "Dark Store City": "city",
    "Inventory Days": "inventory_days",
    "DOI": "inventory_days",
    "Days of Inventory": "inventory_days",
}

BLINKIT_ADS_COLUMN_MAP = {
    "Campaign Name": "campaign_name",
    "campaign_name": "campaign_name",
    "Campaign": "campaign_name",
    "Ad Type": "ad_type",
    "ad_type": "ad_type",
    "Type": "ad_type",
    "Spend": "spend",
    "spend": "spend",
    "Total Spend": "spend",
    "Impressions": "impressions",
    "impressions": "impressions",
    "Clicks": "clicks",
    "clicks": "clicks",
    "CTR": "ctr",
    "ctr": "ctr",
    "Orders": "orders",
    "orders": "orders",
    "Attributed Orders": "orders",
    "Revenue": "revenue",
    "revenue": "revenue",
    "Attributed Revenue": "revenue",
    "ROAS": "roas",
    "roas": "roas",
}


def parse_blinkit_sales_csv(file_bytes: bytes) -> tuple[list[BlinkitProduct], list[BlinkitCityBreakdown]]:
    """Parse Blinkit sales CSV from brands.blinkit.com."""
    df = pd.read_csv(io.BytesIO(file_bytes))
    df = df.rename(columns={c: BLINKIT_SALES_COLUMN_MAP.get(c, c) for c in df.columns})

    products: list[BlinkitProduct] = []
    city_data: dict[str, dict] = {}

    for _, row in df.iterrows():
        units = int(row.get("units_sold", 0))
        revenue = float(row.get("revenue", 0))
        returns = int(row.get("returns", 0))

        inv_days = row.get("inventory_days")
        inv_days = int(inv_days) if pd.notna(inv_days) else None

        products.append(
            BlinkitProduct(
                product_name=str(row.get("product_name", "")),
                sku_id=str(row.get("sku_id", "")),
                category=str(row.get("category", "")),
                mrp=float(row.get("mrp", 0)),
                selling_price=float(row.get("selling_price", 0)),
                units_sold=units,
                revenue=revenue,
                returns=returns,
                return_rate=round((returns / units) * 100, 2) if units > 0 else 0,
                inventory_days=inv_days,
            )
        )

        city = str(row.get("city", "")).strip()
        if city and city != "nan":
            if city not in city_data:
                city_data[city] = {"orders": 0, "revenue": 0.0}
            city_data[city]["orders"] += units
            city_data[city]["revenue"] += revenue

    city_breakdown = [
        BlinkitCityBreakdown(city=city, orders=d["orders"], revenue=round(d["revenue"], 2))
        for city, d in sorted(city_data.items(), key=lambda x: x[1]["revenue"], reverse=True)
    ]

    return products, city_breakdown


def parse_blinkit_ads_csv(file_bytes: bytes) -> list[BlinkitAdMetric]:
    """Parse Blinkit Ads report CSV."""
    df = pd.read_csv(io.BytesIO(file_bytes))
    df = df.rename(columns={c: BLINKIT_ADS_COLUMN_MAP.get(c, c) for c in df.columns})

    ads: list[BlinkitAdMetric] = []
    for _, row in df.iterrows():
        spend = float(row.get("spend", 0))
        revenue = float(row.get("revenue", 0))
        impressions = int(row.get("impressions", 0))
        clicks = int(row.get("clicks", 0))
        orders = int(row.get("orders", 0))

        ads.append(
            BlinkitAdMetric(
                campaign_name=str(row.get("campaign_name", "")),
                ad_type=str(row.get("ad_type", "search_ads")),
                spend=spend,
                impressions=impressions,
                clicks=clicks,
                ctr=round((clicks / impressions) * 100, 2) if impressions > 0 else 0,
                orders=orders,
                revenue=revenue,
                roas=round(revenue / spend, 2) if spend > 0 else 0,
                acos=round((spend / revenue) * 100, 2) if revenue > 0 else 0,
            )
        )
    return ads


def build_blinkit_insight(
    products: list[BlinkitProduct],
    ads: list[BlinkitAdMetric],
    city_breakdown: list[BlinkitCityBreakdown],
    date_range: str = "last_30d",
) -> BlinkitInsight:
    """Build unified Blinkit insight from parsed data."""
    total_revenue = sum(p.revenue for p in products)
    total_units = sum(p.units_sold for p in products)
    total_returns = sum(p.returns for p in products)
    total_ad_spend = sum(a.spend for a in ads)
    total_ad_revenue = sum(a.revenue for a in ads)

    return BlinkitInsight(
        date_range=date_range,
        total_revenue=round(total_revenue, 2),
        total_orders=total_units,
        total_units=total_units,
        avg_order_value=round(total_revenue / total_units, 2) if total_units > 0 else 0,
        return_rate=round((total_returns / total_units) * 100, 2) if total_units > 0 else 0,
        products=sorted(products, key=lambda p: p.revenue, reverse=True),
        ad_metrics=ads,
        city_breakdown=city_breakdown,
        total_ad_spend=round(total_ad_spend, 2),
        total_ad_revenue=round(total_ad_revenue, 2),
        blended_roas=round(total_ad_revenue / total_ad_spend, 2) if total_ad_spend > 0 else 0,
    )
