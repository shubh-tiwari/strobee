# Zepto Integration Setup

**No API available.** Zepto doesn't provide a seller API. Data comes via CSV upload.

## How It Works

1. Founder logs into Zepto Ads Dashboard / Zepto Seller Portal
2. Goes to **Reports** → **Export** → Downloads CSV
3. Uploads the CSV in Strobee → Connect → Zepto → Upload

## Two Types of CSV

### Sales CSV
- Product-level: SKU, category, units, revenue, MRP, returns
- City-level breakdown
- Upload via: `POST /api/zepto/upload/sales`

### Ads CSV
- Campaign performance: spend, impressions, clicks, orders, ROAS
- Upload via: `POST /api/zepto/upload/ads`

## Column Mapping

The parser in `service/zepto/parser.py` handles multiple column name variations automatically.

## Limitations

- Same as Blinkit — not real-time, requires manual CSV uploads
- Founder needs to re-upload periodically for fresh data

## Future

Zepto may release a brand API. Until then, CSV upload is industry-standard for Q-commerce data in India.
