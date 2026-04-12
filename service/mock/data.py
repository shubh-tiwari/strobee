"""
Mock data for 3 Indian D2C brands.

Brand 1: GlowBite Snacks — FMCG selling via Meta Ads + Blinkit + Zepto (Q-Commerce heavy)
Brand 2: Aura Skincare — D2C selling via Shopify + Amazon + Flipkart (Marketplace heavy)
Brand 3: UrbanThread — Fashion brand using all channels (Full stack)
"""

# ─── Brand Credentials ───────────────────────────────────────────────────────

BRANDS = [
    {
        "name": "GlowBite Snacks",
        "email": "founder@glowbite.in",
        "password": "glowbite123",
    },
    {
        "name": "Aura Skincare",
        "email": "ceo@auraskin.in",
        "password": "aura123",
    },
    {
        "name": "UrbanThread",
        "email": "hello@urbanthread.in",
        "password": "urban123",
    },
]

# ─── Brand 1: GlowBite Snacks ────────────────────────────────────────────────
# FMCG brand: Meta Ads + Blinkit + Zepto + Shiprocket

GLOWBITE_META = {
    "spend": 284000,
    "impressions": 4820000,
    "clicks": 72300,
    "ctr": 1.50,
    "cpc": 3.93,
    "cpm": 58.92,
    "total_purchases": 3840,
    "total_purchase_value": 922000,
    "blended_roas": 3.25,
    "campaigns": [
        {
            "campaign_id": "c1",
            "campaign_name": "Protein Bars — Gym Audience",
            "status": "active",
            "spend": 82000,
            "impressions": 1400000,
            "clicks": 22400,
            "ctr": 1.60,
            "cpc": 3.66,
            "cpm": 58.57,
            "purchases": 1240,
            "purchase_value": 347200,
            "roas": 4.23,
        },
        {
            "campaign_id": "c2",
            "campaign_name": "Makhana Chips — Retargeting",
            "status": "active",
            "spend": 48000,
            "impressions": 620000,
            "clicks": 11160,
            "ctr": 1.80,
            "cpc": 4.30,
            "cpm": 77.42,
            "purchases": 890,
            "purchase_value": 213600,
            "roas": 4.45,
        },
        {
            "campaign_id": "c3",
            "campaign_name": "Trail Mix — New Launch",
            "status": "active",
            "spend": 68000,
            "impressions": 1200000,
            "clicks": 16800,
            "ctr": 1.40,
            "cpc": 4.05,
            "cpm": 56.67,
            "purchases": 720,
            "purchase_value": 158400,
            "roas": 2.33,
        },
        {
            "campaign_id": "c4",
            "campaign_name": "Peanut Butter — Broad Awareness",
            "status": "active",
            "spend": 52000,
            "impressions": 980000,
            "clicks": 12740,
            "ctr": 1.30,
            "cpc": 4.08,
            "cpm": 53.06,
            "purchases": 560,
            "purchase_value": 112000,
            "roas": 2.15,
        },
        {
            "campaign_id": "c5",
            "campaign_name": "Granola — Health Influencer Collab",
            "status": "active",
            "spend": 34000,
            "impressions": 620000,
            "clicks": 9200,
            "ctr": 1.48,
            "cpc": 3.70,
            "cpm": 54.84,
            "purchases": 430,
            "purchase_value": 90800,
            "roas": 2.67,
        },
    ],
}

GLOWBITE_BLINKIT = {
    "platform": "blinkit",
    "date_range": "last_30d",
    "total_revenue": 486000,
    "total_orders": 5400,
    "total_units": 8100,
    "avg_order_value": 90,
    "return_rate": 2.1,
    "products": [
        {"product_name": "Protein Bar - Choco Almond (Pack of 6)", "sku_id": "GB-PB-CA6", "category": "Protein Bars", "mrp": 320, "selling_price": 299, "units_sold": 2200, "revenue": 165000, "returns": 44, "return_rate": 2.0, "inventory_days": 8},
        {"product_name": "Makhana Chips - Peri Peri", "sku_id": "GB-MC-PP", "category": "Snacks", "mrp": 150, "selling_price": 129, "units_sold": 1800, "revenue": 116100, "returns": 18, "return_rate": 1.0, "inventory_days": 12},
        {"product_name": "Trail Mix - Classic 200g", "sku_id": "GB-TM-C200", "category": "Trail Mix", "mrp": 280, "selling_price": 249, "units_sold": 1400, "revenue": 87150, "returns": 42, "return_rate": 3.0, "inventory_days": 3},
        {"product_name": "Peanut Butter - Crunchy 500g", "sku_id": "GB-PB-CR500", "category": "Spreads", "mrp": 380, "selling_price": 349, "units_sold": 1200, "revenue": 62100, "returns": 24, "return_rate": 2.0, "inventory_days": 15},
        {"product_name": "Granola - Honey Oats 400g", "sku_id": "GB-GR-HO400", "category": "Breakfast", "mrp": 420, "selling_price": 379, "units_sold": 1500, "revenue": 55650, "returns": 45, "return_rate": 3.0, "inventory_days": 1},
    ],
    "ad_metrics": [
        {"campaign_name": "Protein Bars — Search Boost", "ad_type": "search_ads", "spend": 18000, "impressions": 320000, "clicks": 9600, "ctr": 3.0, "orders": 480, "revenue": 143520, "roas": 7.97, "acos": 12.54},
        {"campaign_name": "Makhana — Brand Ads", "ad_type": "brand_ads", "spend": 12000, "impressions": 180000, "clicks": 3600, "ctr": 2.0, "orders": 216, "revenue": 27864, "roas": 2.32, "acos": 43.06},
    ],
    "city_breakdown": [
        {"city": "Mumbai", "orders": 1620, "revenue": 145800},
        {"city": "Delhi NCR", "orders": 1350, "revenue": 121500},
        {"city": "Bangalore", "orders": 1080, "revenue": 97200},
        {"city": "Pune", "orders": 810, "revenue": 72900},
        {"city": "Hyderabad", "orders": 540, "revenue": 48600},
    ],
    "total_ad_spend": 30000,
    "total_ad_revenue": 171384,
    "blended_roas": 5.71,
    "fill_rate": 87.0,
    "avg_delivery_time_mins": 14,
}

GLOWBITE_ZEPTO = {
    "platform": "zepto",
    "date_range": "last_30d",
    "total_revenue": 312000,
    "total_orders": 3900,
    "total_units": 5850,
    "avg_order_value": 80,
    "return_rate": 1.8,
    "products": [
        {"product_name": "Protein Bar - Choco Almond (Pack of 6)", "sku_id": "GB-PB-CA6", "category": "Protein Bars", "mrp": 320, "selling_price": 299, "units_sold": 1500, "revenue": 112125, "returns": 15, "return_rate": 1.0},
        {"product_name": "Makhana Chips - Peri Peri", "sku_id": "GB-MC-PP", "category": "Snacks", "mrp": 150, "selling_price": 129, "units_sold": 1200, "revenue": 77400, "returns": 24, "return_rate": 2.0},
        {"product_name": "Peanut Butter - Crunchy 500g", "sku_id": "GB-PB-CR500", "category": "Spreads", "mrp": 380, "selling_price": 349, "units_sold": 900, "revenue": 62550, "returns": 18, "return_rate": 2.0},
        {"product_name": "Trail Mix - Classic 200g", "sku_id": "GB-TM-C200", "category": "Trail Mix", "mrp": 280, "selling_price": 249, "units_sold": 750, "revenue": 37350, "returns": 30, "return_rate": 4.0},
        {"product_name": "Granola - Honey Oats 400g", "sku_id": "GB-GR-HO400", "category": "Breakfast", "mrp": 420, "selling_price": 379, "units_sold": 500, "revenue": 22575, "returns": 18, "return_rate": 3.6},
    ],
    "ad_metrics": [
        {"campaign_name": "Protein Bars — Zepto Search", "spend": 14000, "impressions": 240000, "clicks": 7200, "ctr": 3.0, "orders": 360, "revenue": 107640, "roas": 7.69, "acos": 13.0},
    ],
    "city_breakdown": [
        {"city": "Mumbai", "orders": 1170, "revenue": 93600},
        {"city": "Delhi NCR", "orders": 975, "revenue": 78000},
        {"city": "Bangalore", "orders": 780, "revenue": 62400},
        {"city": "Hyderabad", "orders": 585, "revenue": 46800},
        {"city": "Pune", "orders": 390, "revenue": 31200},
    ],
    "total_ad_spend": 14000,
    "total_ad_revenue": 107640,
    "blended_roas": 7.69,
}

GLOWBITE_LOGISTICS = {
    "total_shipments": 2100,
    "total_delivered": 1764,
    "total_rto": 252,
    "total_in_transit": 84,
    "overall_delivery_rate": 84.0,
    "overall_rto_rate": 12.0,
    "avg_delivery_days": 3.2,
    "total_shipping_cost": 147000,
    "avg_shipping_cost": 70,
    "cod_rto_rate": 22.0,
    "prepaid_rto_rate": 4.5,
    "provider_breakdown": [
        {"provider": "shiprocket", "total_shipments": 2100, "delivered": 1764, "rto_count": 252, "in_transit": 84, "delivery_rate": 84.0, "rto_rate": 12.0, "avg_delivery_days": 3.2, "avg_shipping_cost": 70, "cod_shipments": 1260, "prepaid_shipments": 840, "cod_rto_rate": 22.0, "prepaid_rto_rate": 4.5},
    ],
    "city_breakdown": [
        {"city": "Mumbai", "state": "Maharashtra", "total_shipments": 480, "delivered": 432, "rto_count": 34, "rto_rate": 7.1, "avg_delivery_days": 2.1, "is_metro": True},
        {"city": "Delhi", "state": "Delhi", "total_shipments": 420, "delivered": 370, "rto_count": 38, "rto_rate": 9.0, "avg_delivery_days": 2.5, "is_metro": True},
        {"city": "Bangalore", "state": "Karnataka", "total_shipments": 360, "delivered": 310, "rto_count": 32, "rto_rate": 8.9, "avg_delivery_days": 2.8, "is_metro": True},
        {"city": "Lucknow", "state": "Uttar Pradesh", "total_shipments": 180, "delivered": 135, "rto_count": 36, "rto_rate": 20.0, "avg_delivery_days": 4.2, "is_metro": False},
        {"city": "Patna", "state": "Bihar", "total_shipments": 120, "delivered": 78, "rto_count": 36, "rto_rate": 30.0, "avg_delivery_days": 5.8, "is_metro": False},
    ],
    "top_rto_pincodes": [
        {"pincode": "800001", "city": "Patna", "shipments": 45, "rto_count": 18, "rto_rate": 40.0},
        {"pincode": "226001", "city": "Lucknow", "shipments": 38, "rto_count": 13, "rto_rate": 34.2},
    ],
}


# ─── Brand 2: Aura Skincare ──────────────────────────────────────────────────
# D2C skincare brand: Shopify + Amazon + Flipkart

AURA_SHOPIFY = {
    "shop_domain": "auraskin.myshopify.com",
    "period_days": 30,
    "order_summary": {
        "total_orders": 1843,
        "total_revenue": 1247000,
        "avg_order_value": 677,
        "total_refunds": 62400,
        "net_revenue": 1184600,
        "prepaid_orders": 1105,
        "cod_orders": 738,
        "prepaid_revenue": 748000,
        "cod_revenue": 499000,
        "prepaid_pct": 59.9,
        "returned_orders": 221,
        "return_rate": 12.0,
        "cancelled_orders": 74,
        "previous_period_revenue": 1098000,
        "revenue_growth_pct": 13.6,
    },
    "top_skus": [
        {"product_id": "p1", "product_title": "Vitamin C Serum 30ml", "variant_title": None, "sku": "AURA-VCS30", "units_sold": 482, "revenue": 337400, "avg_price": 699, "return_count": 34, "return_rate": 7.1},
        {"product_id": "p2", "product_title": "Niacinamide Face Wash 150ml", "variant_title": None, "sku": "AURA-NFW150", "units_sold": 378, "revenue": 170100, "avg_price": 450, "return_count": 42, "return_rate": 11.1},
        {"product_id": "p3", "product_title": "SPF 50 Sunscreen 50ml", "variant_title": None, "sku": "AURA-SPF50", "units_sold": 312, "revenue": 187200, "avg_price": 600, "return_count": 19, "return_rate": 6.1},
        {"product_id": "p4", "product_title": "Retinol Night Cream 50g", "variant_title": None, "sku": "AURA-RNC50", "units_sold": 245, "revenue": 220500, "avg_price": 900, "return_count": 44, "return_rate": 18.0},
        {"product_id": "p5", "product_title": "Hyaluronic Acid Toner 200ml", "variant_title": None, "sku": "AURA-HAT200", "units_sold": 198, "revenue": 118800, "avg_price": 600, "return_count": 12, "return_rate": 6.1},
        {"product_id": "p6", "product_title": "AHA BHA Exfoliator 100ml", "variant_title": None, "sku": "AURA-ABE100", "units_sold": 156, "revenue": 93600, "avg_price": 600, "return_count": 31, "return_rate": 19.9},
        {"product_id": "p7", "product_title": "Under Eye Cream 15g", "variant_title": None, "sku": "AURA-UEC15", "units_sold": 72, "revenue": 57600, "avg_price": 800, "return_count": 39, "return_rate": 54.2},
    ],
    "city_breakdown": [
        {"city": "Mumbai", "state": "Maharashtra", "orders": 387, "revenue": 262000, "cod_orders": 116, "prepaid_orders": 271, "cod_pct": 30.0},
        {"city": "Delhi NCR", "state": "Delhi", "orders": 342, "revenue": 231600, "cod_orders": 137, "prepaid_orders": 205, "cod_pct": 40.1},
        {"city": "Bangalore", "state": "Karnataka", "orders": 276, "revenue": 186900, "cod_orders": 55, "prepaid_orders": 221, "cod_pct": 19.9},
        {"city": "Hyderabad", "state": "Telangana", "orders": 184, "revenue": 124600, "cod_orders": 74, "prepaid_orders": 110, "cod_pct": 40.2},
        {"city": "Pune", "state": "Maharashtra", "orders": 166, "revenue": 112400, "cod_orders": 50, "prepaid_orders": 116, "cod_pct": 30.1},
        {"city": "Jaipur", "state": "Rajasthan", "orders": 98, "revenue": 66400, "cod_orders": 74, "prepaid_orders": 24, "cod_pct": 75.5},
        {"city": "Lucknow", "state": "Uttar Pradesh", "orders": 88, "revenue": 59600, "cod_orders": 71, "prepaid_orders": 17, "cod_pct": 80.7},
    ],
    "weekly_trends": [
        {"week_start": "2026-02-23", "orders": 412, "revenue": 279000, "avg_order_value": 677},
        {"week_start": "2026-03-02", "orders": 478, "revenue": 323600, "avg_order_value": 677},
        {"week_start": "2026-03-09", "orders": 431, "revenue": 291800, "avg_order_value": 677},
        {"week_start": "2026-03-16", "orders": 522, "revenue": 352600, "avg_order_value": 676},
    ],
    "customer_summary": {
        "total_customers": 1520,
        "new_customers": 1140,
        "returning_customers": 380,
        "repeat_rate": 25.0,
        "avg_lifetime_value": 820,
        "top_cities": [
            {"city": "Mumbai", "customers": 320},
            {"city": "Delhi NCR", "customers": 280},
            {"city": "Bangalore", "customers": 230},
        ],
    },
    "products_count": 24,
    "active_products": 18,
}

AURA_AMAZON = {
    "seller_id": "AURA-IN-SELLER",
    "marketplace": "Amazon.in",
    "order_summary": {
        "total_orders": 892,
        "total_revenue": 534000,
        "units_sold": 1120,
        "avg_order_value": 599,
        "cancelled_orders": 45,
        "returned_orders": 89,
        "return_rate": 10.0,
    },
    "top_products": [
        {"asin": "B0AURA001", "sku": "AURA-VCS30", "title": "Aura Vitamin C Serum 30ml", "price": 699, "quantity_available": 340, "fulfillment_channel": "AFN", "status": "ACTIVE"},
        {"asin": "B0AURA002", "sku": "AURA-SPF50", "title": "Aura SPF 50 Sunscreen 50ml", "price": 599, "quantity_available": 0, "fulfillment_channel": "AFN", "status": "ACTIVE"},
        {"asin": "B0AURA003", "sku": "AURA-NFW150", "title": "Aura Niacinamide Face Wash 150ml", "price": 449, "quantity_available": 180, "fulfillment_channel": "AFN", "status": "ACTIVE"},
        {"asin": "B0AURA004", "sku": "AURA-RNC50", "title": "Aura Retinol Night Cream 50g", "price": 899, "quantity_available": 95, "fulfillment_channel": "MFN", "status": "ACTIVE"},
    ],
    "ad_campaigns": [
        {"campaign_id": "sp1", "campaign_name": "Vitamin C Serum — SP Auto", "campaign_type": "SP", "state": "ENABLED", "daily_budget": 2000, "spend": 42000, "sales": 168000, "acos": 25.0, "roas": 4.0, "impressions": 580000, "clicks": 8700, "orders": 240},
        {"campaign_id": "sp2", "campaign_name": "Sunscreen — SP Manual", "campaign_type": "SP", "state": "ENABLED", "daily_budget": 1500, "spend": 31000, "sales": 93000, "acos": 33.3, "roas": 3.0, "impressions": 420000, "clicks": 6300, "orders": 155},
        {"campaign_id": "sp3", "campaign_name": "Full Catalog — SB", "campaign_type": "SB", "state": "ENABLED", "daily_budget": 1000, "spend": 18000, "sales": 36000, "acos": 50.0, "roas": 2.0, "impressions": 280000, "clicks": 2800, "orders": 60},
    ],
    "total_ad_spend": 91000,
    "total_ad_sales": 297000,
    "blended_acos": 30.6,
    "blended_tacos": 17.0,
}

AURA_FLIPKART = {
    "order_summary": {
        "total_orders": 624,
        "total_revenue": 387000,
        "units_sold": 780,
        "avg_order_value": 620,
        "cancelled_orders": 31,
        "returned_orders": 75,
        "return_rate": 12.0,
        "delivered_orders": 518,
        "delivery_rate": 83.0,
        "top_cities": [
            {"city": "Delhi NCR", "orders": 156},
            {"city": "Mumbai", "orders": 125},
            {"city": "Bangalore", "orders": 94},
            {"city": "Hyderabad", "orders": 75},
            {"city": "Chennai", "orders": 62},
        ],
    },
    "active_listings": 16,
    "out_of_stock_listings": 3,
    "top_listings": [
        {"listing_id": "L1", "sku": "AURA-VCS30", "product_title": "Aura Vitamin C Serum 30ml", "mrp": 799, "selling_price": 699, "stock": 220, "fulfillment_type": "FA", "state": "ACTIVE"},
        {"listing_id": "L2", "sku": "AURA-SPF50", "product_title": "Aura SPF 50 Sunscreen 50ml", "mrp": 699, "selling_price": 599, "stock": 0, "fulfillment_type": "FA", "state": "ACTIVE"},
    ],
    "ad_campaigns": [
        {"campaign_id": "pla1", "campaign_name": "Vitamin C — PLA", "campaign_type": "PLA", "status": "ACTIVE", "daily_budget": 1500, "spend": 28000, "revenue": 84000, "roas": 3.0, "impressions": 320000, "clicks": 6400, "orders": 140},
        {"campaign_id": "pla2", "campaign_name": "Sunscreen — PLA", "campaign_type": "PLA", "status": "ACTIVE", "daily_budget": 1000, "spend": 18000, "revenue": 41400, "roas": 2.3, "impressions": 210000, "clicks": 4200, "orders": 69},
    ],
    "total_ad_spend": 46000,
    "total_ad_revenue": 125400,
    "blended_roas": 2.73,
}

AURA_LOGISTICS = {
    "total_shipments": 3200,
    "total_delivered": 2688,
    "total_rto": 384,
    "total_in_transit": 128,
    "overall_delivery_rate": 84.0,
    "overall_rto_rate": 12.0,
    "avg_delivery_days": 3.8,
    "total_shipping_cost": 224000,
    "avg_shipping_cost": 70,
    "cod_rto_rate": 28.0,
    "prepaid_rto_rate": 3.8,
    "provider_breakdown": [
        {"provider": "delhivery", "total_shipments": 1920, "delivered": 1670, "rto_count": 173, "in_transit": 77, "delivery_rate": 87.0, "rto_rate": 9.0, "avg_delivery_days": 3.2, "avg_shipping_cost": 65, "cod_shipments": 768, "prepaid_shipments": 1152, "cod_rto_rate": 18.0, "prepaid_rto_rate": 3.0},
        {"provider": "xpressbees", "total_shipments": 1280, "delivered": 1018, "rto_count": 211, "in_transit": 51, "delivery_rate": 79.5, "rto_rate": 16.5, "avg_delivery_days": 4.8, "avg_shipping_cost": 78, "cod_shipments": 640, "prepaid_shipments": 640, "cod_rto_rate": 32.0, "prepaid_rto_rate": 5.0},
    ],
    "city_breakdown": [
        {"city": "Mumbai", "state": "Maharashtra", "total_shipments": 640, "delivered": 582, "rto_count": 38, "rto_rate": 5.9, "avg_delivery_days": 2.2, "is_metro": True},
        {"city": "Delhi", "state": "Delhi", "total_shipments": 576, "delivered": 510, "rto_count": 46, "rto_rate": 8.0, "avg_delivery_days": 2.8, "is_metro": True},
        {"city": "Bangalore", "state": "Karnataka", "total_shipments": 448, "delivered": 399, "rto_count": 31, "rto_rate": 6.9, "avg_delivery_days": 3.0, "is_metro": True},
        {"city": "Jaipur", "state": "Rajasthan", "total_shipments": 192, "delivered": 134, "rto_count": 48, "rto_rate": 25.0, "avg_delivery_days": 4.8, "is_metro": False},
        {"city": "Lucknow", "state": "UP", "total_shipments": 160, "delivered": 104, "rto_count": 48, "rto_rate": 30.0, "avg_delivery_days": 5.5, "is_metro": False},
    ],
    "top_rto_pincodes": [
        {"pincode": "302001", "city": "Jaipur", "shipments": 52, "rto_count": 21, "rto_rate": 40.4},
        {"pincode": "226001", "city": "Lucknow", "shipments": 48, "rto_count": 19, "rto_rate": 39.6},
        {"pincode": "110085", "city": "Delhi", "shipments": 35, "rto_count": 12, "rto_rate": 34.3},
    ],
}


# ─── Brand 3: UrbanThread ────────────────────────────────────────────────────
# Fashion brand: Shopify + Meta + Google + Amazon + Flipkart + Shiprocket + Blinkit

URBAN_SHOPIFY = {
    "shop_domain": "urbanthread.myshopify.com",
    "period_days": 30,
    "order_summary": {
        "total_orders": 2456,
        "total_revenue": 3684000,
        "avg_order_value": 1500,
        "total_refunds": 184200,
        "net_revenue": 3499800,
        "prepaid_orders": 982,
        "cod_orders": 1474,
        "prepaid_revenue": 1473000,
        "cod_revenue": 2211000,
        "prepaid_pct": 40.0,
        "returned_orders": 491,
        "return_rate": 20.0,
        "cancelled_orders": 123,
        "previous_period_revenue": 3950000,
        "revenue_growth_pct": -6.7,
    },
    "top_skus": [
        {"product_id": "u1", "product_title": "Oversized Cotton Tee - Black", "variant_title": "L", "sku": "UT-OCT-BLK-L", "units_sold": 680, "revenue": 612000, "avg_price": 900, "return_count": 102, "return_rate": 15.0},
        {"product_id": "u2", "product_title": "Cargo Joggers - Olive", "variant_title": "M", "sku": "UT-CJ-OLV-M", "units_sold": 520, "revenue": 780000, "avg_price": 1500, "return_count": 130, "return_rate": 25.0},
        {"product_id": "u3", "product_title": "Linen Shirt - White", "variant_title": "L", "sku": "UT-LS-WHT-L", "units_sold": 410, "revenue": 738000, "avg_price": 1800, "return_count": 62, "return_rate": 15.1},
        {"product_id": "u4", "product_title": "Streetwear Hoodie - Grey", "variant_title": "XL", "sku": "UT-SH-GRY-XL", "units_sold": 340, "revenue": 748000, "avg_price": 2200, "return_count": 85, "return_rate": 25.0},
        {"product_id": "u5", "product_title": "Relaxed Fit Jeans - Blue", "variant_title": "32", "sku": "UT-RFJ-BLU-32", "units_sold": 280, "revenue": 504000, "avg_price": 1800, "return_count": 70, "return_rate": 25.0},
    ],
    "city_breakdown": [
        {"city": "Mumbai", "state": "Maharashtra", "orders": 540, "revenue": 810000, "cod_orders": 270, "prepaid_orders": 270, "cod_pct": 50.0},
        {"city": "Delhi NCR", "state": "Delhi", "orders": 490, "revenue": 735000, "cod_orders": 294, "prepaid_orders": 196, "cod_pct": 60.0},
        {"city": "Bangalore", "state": "Karnataka", "orders": 368, "revenue": 552000, "cod_orders": 110, "prepaid_orders": 258, "cod_pct": 29.9},
        {"city": "Hyderabad", "state": "Telangana", "orders": 245, "revenue": 367500, "cod_orders": 147, "prepaid_orders": 98, "cod_pct": 60.0},
        {"city": "Kolkata", "state": "West Bengal", "orders": 196, "revenue": 294000, "cod_orders": 157, "prepaid_orders": 39, "cod_pct": 80.1},
        {"city": "Indore", "state": "MP", "orders": 147, "revenue": 220500, "cod_orders": 125, "prepaid_orders": 22, "cod_pct": 85.0},
    ],
    "weekly_trends": [
        {"week_start": "2026-02-23", "orders": 580, "revenue": 870000, "avg_order_value": 1500},
        {"week_start": "2026-03-02", "orders": 645, "revenue": 967500, "avg_order_value": 1500},
        {"week_start": "2026-03-09", "orders": 598, "revenue": 897000, "avg_order_value": 1500},
        {"week_start": "2026-03-16", "orders": 633, "revenue": 949500, "avg_order_value": 1500},
    ],
    "customer_summary": {
        "total_customers": 2100,
        "new_customers": 1785,
        "returning_customers": 315,
        "repeat_rate": 15.0,
        "avg_lifetime_value": 1755,
        "top_cities": [
            {"city": "Mumbai", "customers": 450},
            {"city": "Delhi NCR", "customers": 410},
            {"city": "Bangalore", "customers": 310},
        ],
    },
    "products_count": 86,
    "active_products": 62,
}

URBAN_META = {
    "spend": 520000,
    "impressions": 8200000,
    "clicks": 131200,
    "ctr": 1.60,
    "cpc": 3.96,
    "cpm": 63.41,
    "total_purchases": 2100,
    "total_purchase_value": 1680000,
    "blended_roas": 3.23,
    "campaigns": [
        {"campaign_id": "um1", "campaign_name": "Oversized Tees — Reels UGC", "status": "active", "spend": 142000, "impressions": 2400000, "clicks": 40800, "ctr": 1.70, "cpc": 3.48, "cpm": 59.17, "purchases": 680, "purchase_value": 612000, "roas": 4.31},
        {"campaign_id": "um2", "campaign_name": "Cargo Collection — Retarget", "status": "active", "spend": 98000, "impressions": 1200000, "clicks": 21600, "ctr": 1.80, "cpc": 4.54, "cpm": 81.67, "purchases": 420, "purchase_value": 378000, "roas": 3.86},
        {"campaign_id": "um3", "campaign_name": "Summer Linen — Prospecting", "status": "active", "spend": 124000, "impressions": 2100000, "clicks": 31500, "ctr": 1.50, "cpc": 3.94, "cpm": 59.05, "purchases": 480, "purchase_value": 336000, "roas": 2.71},
        {"campaign_id": "um4", "campaign_name": "Hoodie Drop — Hype Launch", "status": "active", "spend": 86000, "impressions": 1500000, "clicks": 21000, "ctr": 1.40, "cpc": 4.10, "cpm": 57.33, "purchases": 310, "purchase_value": 217000, "roas": 2.52},
        {"campaign_id": "um5", "campaign_name": "Jeans — Broad Male 18-35", "status": "active", "spend": 70000, "impressions": 1000000, "clicks": 16300, "ctr": 1.63, "cpc": 4.29, "cpm": 70.00, "purchases": 210, "purchase_value": 137000, "roas": 1.96},
    ],
}

URBAN_GOOGLE = {
    "total_spend": 180000,
    "total_impressions": 2400000,
    "total_clicks": 48000,
    "total_conversions": 720,
    "total_conversions_value": 648000,
    "blended_roas": 3.60,
    "blended_ctr": 2.0,
    "campaigns": [
        {"campaign_id": "ug1", "campaign_name": "Brand Search — UrbanThread", "status": "ENABLED", "spend": 42000, "impressions": 580000, "clicks": 17400, "ctr": 3.0, "conversions": 348, "conversions_value": 313200, "cost_per_conversion": 121, "roas": 7.46},
        {"campaign_id": "ug2", "campaign_name": "Shopping — All Products", "status": "ENABLED", "spend": 68000, "impressions": 920000, "clicks": 16560, "ctr": 1.8, "conversions": 215, "conversions_value": 193500, "cost_per_conversion": 316, "roas": 2.85},
        {"campaign_id": "ug3", "campaign_name": "PMax — Fashion India", "status": "ENABLED", "spend": 52000, "impressions": 680000, "clicks": 10200, "ctr": 1.5, "conversions": 118, "conversions_value": 106200, "cost_per_conversion": 441, "roas": 2.04},
        {"campaign_id": "ug4", "campaign_name": "Display — Retarget Cart", "status": "ENABLED", "spend": 18000, "impressions": 220000, "clicks": 3840, "ctr": 1.75, "conversions": 39, "conversions_value": 35100, "cost_per_conversion": 462, "roas": 1.95},
    ],
}

URBAN_LOGISTICS = {
    "total_shipments": 4800,
    "total_delivered": 3840,
    "total_rto": 720,
    "total_in_transit": 240,
    "overall_delivery_rate": 80.0,
    "overall_rto_rate": 15.0,
    "avg_delivery_days": 4.1,
    "total_shipping_cost": 384000,
    "avg_shipping_cost": 80,
    "cod_rto_rate": 30.0,
    "prepaid_rto_rate": 5.0,
    "provider_breakdown": [
        {"provider": "delhivery", "total_shipments": 2880, "delivered": 2390, "rto_count": 346, "in_transit": 144, "delivery_rate": 83.0, "rto_rate": 12.0, "avg_delivery_days": 3.5, "avg_shipping_cost": 72, "cod_shipments": 1440, "prepaid_shipments": 1440, "cod_rto_rate": 22.0, "prepaid_rto_rate": 4.0},
        {"provider": "shiprocket", "total_shipments": 1920, "delivered": 1450, "rto_count": 374, "in_transit": 96, "delivery_rate": 75.5, "rto_rate": 19.5, "avg_delivery_days": 5.0, "avg_shipping_cost": 92, "cod_shipments": 1344, "prepaid_shipments": 576, "cod_rto_rate": 35.0, "prepaid_rto_rate": 7.0},
    ],
    "city_breakdown": [
        {"city": "Mumbai", "state": "Maharashtra", "total_shipments": 960, "delivered": 845, "rto_count": 77, "rto_rate": 8.0, "avg_delivery_days": 2.5, "is_metro": True},
        {"city": "Delhi", "state": "Delhi", "total_shipments": 864, "delivered": 726, "rto_count": 104, "rto_rate": 12.0, "avg_delivery_days": 3.0, "is_metro": True},
        {"city": "Kolkata", "state": "West Bengal", "total_shipments": 384, "delivered": 269, "rto_count": 92, "rto_rate": 24.0, "avg_delivery_days": 5.2, "is_metro": True},
        {"city": "Indore", "state": "MP", "total_shipments": 288, "delivered": 184, "rto_count": 86, "rto_rate": 29.9, "avg_delivery_days": 5.8, "is_metro": False},
        {"city": "Patna", "state": "Bihar", "total_shipments": 192, "delivered": 106, "rto_count": 75, "rto_rate": 39.1, "avg_delivery_days": 6.5, "is_metro": False},
    ],
    "top_rto_pincodes": [
        {"pincode": "800020", "city": "Patna", "shipments": 62, "rto_count": 28, "rto_rate": 45.2},
        {"pincode": "452001", "city": "Indore", "shipments": 55, "rto_count": 22, "rto_rate": 40.0},
        {"pincode": "700001", "city": "Kolkata", "shipments": 48, "rto_count": 17, "rto_rate": 35.4},
    ],
}
