# Amazon Integration Setup

**Complexity: High** — requires AWS account, Seller Central developer registration, and seller authorization. Best done on a call with the founder.

## 1. Register as a Developer on Amazon Seller Central

1. Go to [sellercentral.amazon.in](https://sellercentral.amazon.in)
2. Log in with your Amazon Seller account
3. Go to **Apps & Services** → **Develop Apps**
4. Click **Register as Developer** (if not already)
5. Fill in:
   - Developer name: Strobee
   - Data protection policy URL: `https://strobee.in/privacy` (create a basic one)
6. Submit — approval takes **1-3 business days**

## 2. Create an SP-API App

After developer registration is approved:

1. Go to **Apps & Services** → **Develop Apps** → **Add new app client**
2. Fill in:
   - App name: Strobee
   - API type: **SP-API**
   - OAuth redirect URI: `https://api.strobee.in/api/amazon/auth/callback`
3. After creation, you get:
   - **LWA Client ID** → this is your `AMAZON_CLIENT_ID`
   - **LWA Client Secret** → this is your `AMAZON_CLIENT_SECRET`

## 3. Create an AWS IAM Role (required by SP-API)

Amazon SP-API requires an AWS IAM role. This is a one-time setup:

1. Go to [AWS Console](https://console.aws.amazon.com) → **IAM** → **Roles**
2. Click **Create Role**:
   - Trusted entity: **Another AWS account**
   - Account ID: your own AWS account ID
3. Attach policy: **No policy needed** (the role just needs to exist)
4. Name: `StrobeeSPAPI`
5. Copy the **Role ARN** (looks like `arn:aws:iam::123456789:role/StrobeeSPAPI`)
6. Go back to Seller Central → your app → paste the IAM Role ARN

## 4. How a Founder Connects Their Amazon Account

The founder needs to authorize your app to access their seller data:

1. In Strobee → Connect → Amazon → they click "Connect"
2. This redirects to:
   ```
   https://sellercentral.amazon.in/apps/authorize/consent
   ?application_id=YOUR_APP_ID
   &state=brand_id
   ```
3. Seller logs in → clicks **Authorize**
4. Amazon redirects back with an authorization code
5. Your backend exchanges the code for a **refresh_token**
6. Refresh token saved (encrypted) — used to get access tokens on demand

**OR (simpler for MVP):**

The founder manually generates a refresh token:
1. Go to Seller Central → **Apps & Services** → **Develop Apps**
2. Click on your authorized app → **Authorize**
3. Copy the **Refresh Token**
4. Paste in Strobee connect form

## 5. Set Environment Variables

```
AMAZON_CLIENT_ID=amzn1.application-oa2-client.xxxxx
AMAZON_CLIENT_SECRET=xxxxx
```

Seller-specific data (stored per brand in DB, not env):
- `refresh_token` — from authorization
- `seller_id` — visible on Seller Central homepage
- `marketplace_id` — `A21TJRUUN4KGV` for India (hardcoded)

## 6. Data Fetched

| Data | API |
|---|---|
| Orders, revenue, returns | SP-API `/orders/v0/orders` |
| Product listings, inventory | SP-API `/listings/2021-08-01/items` |
| Ad campaigns, ROAS, ACoS | Amazon Ads API `/sp/campaigns/list` |

## Notes

- Refresh tokens are **permanent** (don't expire unless revoked)
- Access tokens last **1 hour** — auto-refreshed using refresh_token
- Marketplace ID for India: `A21TJRUUN4KGV` (hardcoded in config)
- Amazon Ads API is separate from SP-API but uses the same LWA credentials
- This is the most complex integration — recommend doing it on a call with the founder
