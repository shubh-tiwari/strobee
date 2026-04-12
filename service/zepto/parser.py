import pandas as pd
import io
from service.zepto.models import (
    ZeptoProduct,
    ZeptoAdMetric,
    ZeptoCityBreakdown,
    ZeptoInsight,
)

# Zepto Ads Dashboard CSV column mapping
# Columns vary — this maps common Zepto export formats to normalised names
ZEPTO_SALES_COLUMN_MAP = {
    "Product Name": "product_name",
    "product_name": "product_name",
    "SKU ID": "sku_id",
    "sku_id": "sku_id",
    "SKU": "sku_id",
    "Category": "category",
    "category": "category",
    "MRP": "mrp",
    "mrp": "mrp",
    "Selling Price": "selling_price",
    "selling_price": "selling_price",
    "SP": "selling_price",
    "Units Sold": "units_sold",
    "units_sold": "units_sold",
    "Qty": "units_sold",
    "Quantity": "units_sold",
    "Revenue": "revenue",
    "revenue": "revenue",
    "GMV": "revenue",
    "Returns": "returns",
    "returns": "returns",
    "Return Units": "returns",
    "City": "city",
    "city": "city",
    "Delivery City": "city",
}

ZEPTO_ADS_COLUMN_MAP = {
    "Campaign Name": "campaign_name",
    "campaign_name": "campaign_name",
    "Campaign": "campaign_name",
    "Spend": "spend",
    "spend": "spend",
    "Ad Spend": "spend",
    "Impressions": "impressions",
    "impressions": "impressions",
    "Clicks": "clicks",
    "clicks": "clicks",
    "CTR": "ctr",
    "ctr": "ctr",
    "Orders": "orders",
    "orders": "orders",
    "Conversions": "orders",
    "Revenue": "revenue",
    "revenue": "revenue",
    "Ad Revenue": "revenue",
    "ROAS": "roas",
    "roas": "roas",
}


def parse_zepto_sales_csv(file_bytes: bytes) -> tuple[list[ZeptoProduct], list[ZeptoCityBreakdown]]:
    """Parse Zepto sales/order CSV export."""
    df = pd.read_csv(io.BytesIO(file_bytes))
    df = df.rename(columns={c: ZEPTO_SALES_COLUMN_MAP.get(c, c) for c in df.columns})

    products: list[ZeptoProduct] = []
    city_data: dict[str, dict] = {}

    for _, row in df.iterrows():
        units = int(row.get("units_sold", 0))
        revenue = float(row.get("revenue", 0))
        returns = int(row.get("returns", 0))

        products.append(
            ZeptoProduct(
                product_name=str(row.get("product_name", "")),
                sku_id=str(row.get("sku_id", "")),
                category=str(row.get("category", "")),
                mrp=float(row.get("mrp", 0)),
                selling_price=float(row.get("selling_price", 0)),
                units_sold=units,
                revenue=revenue,
                returns=returns,
                return_rate=round((returns / units) * 100, 2) if units > 0 else 0,
            )
        )

        city = str(row.get("city", "")).strip()
        if city and city != "nan":
            if city not in city_data:
                city_data[city] = {"orders": 0, "revenue": 0.0}
            city_data[city]["orders"] += units
            city_data[city]["revenue"] += revenue

    city_breakdown = [
        ZeptoCityBreakdown(city=city, orders=d["orders"], revenue=round(d["revenue"], 2))
        for city, d in sorted(city_data.items(), key=lambda x: x[1]["revenue"], reverse=True)
    ]

    return products, city_breakdown


def parse_zepto_ads_csv(file_bytes: bytes) -> list[ZeptoAdMetric]:
    """Parse Zepto Ads Dashboard CSV export."""
    df = pd.read_csv(io.BytesIO(file_bytes))
    df = df.rename(columns={c: ZEPTO_ADS_COLUMN_MAP.get(c, c) for c in df.columns})

    ads: list[ZeptoAdMetric] = []
    for _, row in df.iterrows():
        spend = float(row.get("spend", 0))
        revenue = float(row.get("revenue", 0))
        impressions = int(row.get("impressions", 0))
        clicks = int(row.get("clicks", 0))
        orders = int(row.get("orders", 0))

        ads.append(
            ZeptoAdMetric(
                campaign_name=str(row.get("campaign_name", "")),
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


def build_zepto_insight(
    products: list[ZeptoProduct],
    ads: list[ZeptoAdMetric],
    city_breakdown: list[ZeptoCityBreakdown],
    date_range: str = "last_30d",
) -> ZeptoInsight:
    """Build a unified Zepto insight from parsed data."""
    total_revenue = sum(p.revenue for p in products)
    total_units = sum(p.units_sold for p in products)
    total_returns = sum(p.returns for p in products)
    total_ad_spend = sum(a.spend for a in ads)
    total_ad_revenue = sum(a.revenue for a in ads)

    return ZeptoInsight(
        date_range=date_range,
        total_revenue=round(total_revenue, 2),
        total_orders=total_units,  # Zepto CSV typically has unit-level rows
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
