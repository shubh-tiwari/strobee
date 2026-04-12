# Logistics Providers Setup

All 7 logistics providers are already production-ready. Each uses different auth:

## Provider Auth Summary

| Provider | Auth Type | What Founder Provides | Token Expiry |
|---|---|---|---|
| **Shiprocket** | Email + Password | Their Shiprocket login credentials | 10 days (auto-refreshed) |
| **Delhivery** | API Token | Token from Delhivery dashboard | Never expires |
| **XpressBees** | API Token | Token from XpressBees dashboard | Never expires |
| **BlueDart** | API Key + Licence | Keys from BlueDart portal | Never expires |
| **Ecom Express** | Username + API Key | From Ecom Express account manager | Never expires |
| **DTDC** | API Key | From DTDC API portal | Never expires |
| **Shadowfax** | API Token | From Shadowfax dashboard | Never expires |

## Shiprocket (most common)

Most Indian D2C brands use Shiprocket. The founder just needs their login:

1. In Strobee → Connect → Shiprocket
2. Enter their Shiprocket email + password
3. Strobee authenticates → gets JWT token (10-day validity)
4. Email + password encrypted → stored in DB for auto-refresh

**Where to find credentials:** The founder uses these to log into shiprocket.in daily. They already know them.

**Auto-refresh:** Every 6 hours, the cron re-authenticates using stored credentials to get a fresh JWT. The founder never needs to reconnect.

## Delhivery

1. Founder logs into [track.delhivery.com](https://track.delhivery.com)
2. Go to **Settings** → **API** → copy the **API Token**
3. Paste in Strobee connect form

**Where to help on a call:** The API section is under Settings → API Setup → Token. Some accounts need to request API access from their Delhivery account manager first.

## XpressBees

1. Founder contacts their XpressBees account manager
2. Asks for "API token for integration"
3. Paste in Strobee connect form

**Note:** XpressBees doesn't have a self-service API portal. Token comes from their account manager or tech team.

## BlueDart

1. Founder contacts BlueDart API team
2. Gets an API key + licence key
3. Paste in Strobee connect form

**Note:** BlueDart API access typically requires a contract. Most BlueDart users already have these if they're integrated with a WMS.

## Ecom Express

1. Founder contacts their Ecom Express account manager
2. Gets username + API key
3. Paste in Strobee connect form

## DTDC

1. Founder logs into DTDC merchant portal
2. Go to API section → copy API key
3. Paste in Strobee connect form

## Shadowfax

1. Founder contacts Shadowfax account manager
2. Gets API bearer token
3. Paste in Strobee connect form

---

## No Environment Variables Needed

All logistics credentials are **per-brand** — stored in the integrations table, not in `.env`. No global app registration needed for any provider.

## What Data Is Fetched

Same for all providers (normalized to a common model):

| Data | Details |
|---|---|
| Shipments | AWB, order ID, status, city, pincode |
| Status tracking | DELIVERED, RTO, IN_TRANSIT, OUT_FOR_DELIVERY, etc. |
| Delivery metrics | Avg delivery days, delivery rate, RTO rate |
| COD vs Prepaid | RTO breakdown by payment method |
| City breakdown | Per-city delivery performance |
| Pincode analysis | High-RTO pincodes flagged |
| Provider scoring | 0-100 score based on delivery, RTO, speed, cost |

## Realistic Onboarding

For first 10 users:

```
Shiprocket:  Founder knows their login. Takes 10 seconds.
Delhivery:   Help them find API token on a call. 2 minutes.
Others:      "Email your account manager and ask for API token."
             Most will come back in 1-2 days with it.
```

**Priority:** 80% of Indian D2C brands use Shiprocket or Delhivery. Focus on these two.
