# Flipkart Integration Setup

**Complexity: Medium** — no OAuth, founder manually copies API credentials from Flipkart Seller Dashboard.

## 1. Get API Credentials from Flipkart Seller Hub

The founder does this on their own Flipkart Seller account:

1. Go to [seller.flipkart.com](https://seller.flipkart.com)
2. Log in with their seller account
3. Go to **Settings** → **API Integration** (or **My Account** → **API Keys**)
4. If API access isn't enabled, they need to raise a support ticket to Flipkart:
   - Email: `seller-api@flipkart.com`
   - Subject: "Enable API access for seller account"
   - This can take **3-5 business days**
5. Once enabled, they'll see:
   - **Client ID** (Application ID)
   - **Client Secret**
6. Copy both → paste in Strobee connect form

## 2. How It Works in Strobee

1. Founder goes to Connect → Flipkart
2. Enters Client ID + Client Secret
3. Strobee backend:
   - Uses client credentials to get an access token from Flipkart OAuth
   - Fetches orders, listings, and ad data
   - Saves credentials encrypted in DB

## 3. No Environment Variables Needed

Flipkart credentials are **per-seller** — stored in the integrations table per brand, not in `.env`. No global app registration required.

## 4. Connect Flow

```
Founder pastes Client ID + Client Secret
    ↓
POST /api/integrations/flipkart/connect
    { client_id: "xxx", client_secret: "yyy" }
    ↓
Backend stores (encrypted):
    access_token = client_id (encrypted)
    refresh_token = client_secret (encrypted)
    ↓
When fetching data, FlipkartClient authenticates:
    POST https://seller.flipkart.com/napi/client/token
    { client_id, client_secret, grant_type: "client_credentials" }
    → gets access_token → uses for API calls
    ↓
Data fetched: orders, listings, ads
```

## 5. Data Fetched

| Data | API Endpoint |
|---|---|
| Orders (pre/post dispatch) | `/napi/seller/orders/search` |
| Product listings, stock | `/napi/seller/listings` |
| Ad campaigns, ROAS | `/api/v1/campaigns` |
| City-level breakdown | Extracted from order addresses |

## 6. Helping the Founder (for onboarding calls)

Most founders won't find the API section easily. On a call:

1. Ask them to share their Flipkart Seller Hub screen
2. Navigate to Settings → API Integration
3. If not available, tell them:
   > "Send an email to seller-api@flipkart.com saying 'Please enable API access for my seller account [seller ID]'. It takes 3-5 days."
4. Once they have credentials, paste in Strobee — takes 10 seconds

## Notes

- Flipkart doesn't have public OAuth like Shopify/Meta — it's credential-based
- Not all sellers have API access enabled by default
- Client credentials grant gives a short-lived token (auto-refreshed on each request)
- Ad campaigns API may not be available for all sellers
- Credentials encrypted at rest in DB (Fernet AES-128)
