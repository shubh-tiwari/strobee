# Google Ads Integration Setup

## 1. Create a Google Cloud Project (free)

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Click **New Project** → Name: `Strobee` → Create
3. Select the project

## 2. Enable Google Ads API

1. Go to **APIs & Services** → **Library**
2. Search "Google Ads API" → Click → **Enable**

## 3. Create OAuth Credentials

1. Go to **APIs & Services** → **Credentials**
2. Click **Create Credentials** → **OAuth 2.0 Client ID**
3. If prompted, configure the **OAuth consent screen** first:
   - User type: **External**
   - App name: Strobee
   - Support email: your email
   - Scopes: add `https://www.googleapis.com/auth/adwords`
   - Test users: add your own Google email
4. Back to **Credentials** → **Create OAuth Client ID**:
   - Application type: **Web application**
   - Name: Strobee
   - Authorized redirect URIs:
     ```
     https://api.strobee.in/api/google/auth/callback
     http://localhost:8001/api/google/auth/callback
     ```
5. Copy:
   - **Client ID** → set as `GOOGLE_CLIENT_ID`
   - **Client Secret** → set as `GOOGLE_CLIENT_SECRET`

## 4. Get a Developer Token

This is separate from OAuth — it's needed for Google Ads API access.

1. Go to [ads.google.com](https://ads.google.com) → log in
2. Go to **Tools & Settings** → **API Center**
3. If you don't see API Center, create a Google Ads Manager account at [ads.google.com/home/tools/manager-accounts](https://ads.google.com/home/tools/manager-accounts/)
4. In API Center → **Apply for access** (Basic access is free for development)
5. Copy the **Developer Token** → set as `GOOGLE_DEVELOPER_TOKEN`

**Note:** Developer token approval can take 1-3 days. For testing, you get a test token immediately that works against test accounts.

## 5. Set Environment Variables

**Local (.env):**
```
GOOGLE_CLIENT_ID=your_client_id_here
GOOGLE_CLIENT_SECRET=your_client_secret_here
GOOGLE_DEVELOPER_TOKEN=your_developer_token_here
```

**Railway:** Add the same variables in your backend service → Variables tab.

## 6. Test the OAuth Flow

1. Start your backend
2. Login to Strobee → Connect → Google Ads → "Connect via OAuth"
3. Google login page → select account → approve permissions
4. Redirected back → access token + refresh token saved
5. Token encrypted → saved in DB

## OAuth Flow Diagram

```
User clicks "Connect Google Ads"
    ↓
Backend generates OAuth URL:
    https://accounts.google.com/o/oauth2/v2/auth
    ?client_id=GOOGLE_CLIENT_ID
    &redirect_uri=https://api.strobee.in/api/google/auth/callback
    &response_type=code
    &scope=https://www.googleapis.com/auth/adwords
    &access_type=offline
    &prompt=consent
    &state=brand_id
    ↓
User logs in to Google → approves permissions
    ↓
Google redirects to callback with authorization code
    ↓
Backend exchanges code for:
    - access_token (expires in 1 hour)
    - refresh_token (permanent — used to get new access tokens)
    ↓
Both tokens encrypted → saved in integrations table
    ↓
Done! Strobee can now query Google Ads via GAQL.
```

## Token Lifecycle

```
Day 0:    User connects → access_token (1hr) + refresh_token (permanent)
Every hr: Cron checks → if access_token expired → uses refresh_token to get new one
          (handled by google-ads Python SDK automatically)
```

The refresh_token never expires unless the user revokes access.

## Data Fetched

| Data | GAQL Query |
|---|---|
| Campaign performance | `SELECT campaign.name, metrics.cost_micros, metrics.conversions_value FROM campaign` |
| Keyword performance | `SELECT ad_group_criterion.keyword.text, metrics.conversions FROM keyword_view` |
| Account-level metrics | Aggregated from campaign data |

## Notes

- Uses the official `google-ads` Python SDK
- All monetary values come as **micros** (divide by 1,000,000 for actual amount)
- Customer ID format: `123-456-7890` (dashes removed internally)
- Access token auto-refreshed by SDK using refresh_token
- Developer token required in addition to OAuth (unique to Google Ads API)
- Free for development/testing, no API call charges
