# Blinkit Integration Setup

**No API available.** Blinkit doesn't provide a seller API. Data comes via CSV upload.

## How It Works

1. Founder logs into [brands.blinkit.com](https://brands.blinkit.com)
2. Goes to **Reports** → **Download CSV**
3. Uploads the CSV in Strobee → Connect → Blinkit → Upload

## What the CSV Contains

- Product-level sales (SKU, units, revenue, MRP)
- City/dark store breakdown
- Inventory levels (days of stock remaining)
- Return rate per product
- Ad campaign performance (if they run Blinkit ads)

## Column Mapping

The parser in `service/blinkit/parser.py` handles multiple column name variations automatically. No manual mapping needed.

## Limitations

- Data is as fresh as the last CSV upload (not real-time)
- Founder must re-upload weekly for updated data
- No automated refresh possible (Blinkit doesn't expose APIs)

## Future

When Blinkit releases a seller API (rumored), we can switch to automated data fetching. Until then, CSV is the only option — every D2C tool has this same limitation.
