# Meta Ads Integration Setup

## 1. Create a Meta App (free)

1. Go to [developers.facebook.com](https://developers.facebook.com)
2. Click **My Apps** → **Create App**
3. Select **Business** type
4. Fill in:
   - **App name:** Strobee
   - **Contact email:** your email
5. After creation, go to **App settings** → **Basic**:
   - Copy **App ID** → set as `META_APP_ID`
   - Copy **App Secret** → set as `META_APP_SECRET`

## 2. Configure OAuth

1. In your Meta app dashboard → **Add Product** → **Facebook Login** → **Set Up**
2. Go to **Facebook Login** → **Settings**:
   - **Valid OAuth Redirect URIs:**
     ```
     https://api.strobee.in/api/meta/auth/callback
     http://localhost:8001/api/meta/auth/callback
     ```
3. Go to **App Settings** → **Advanced**:
   - **App Mode:** Set to **Live** when ready for real users (Development mode works for testing with your own account)

## 3. Add Required Permissions

In **App Review** → **Permissions and Features**, request:
- `ads_management` — read ad account data
- `ads_read` — read campaign insights

For **Development mode**, these work automatically with your own account. For other users, you'll need to submit for App Review (takes 1-2 weeks).

## 4. Set Environment Variables

**Local (.env):**
```
META_APP_ID=your_app_id_here
META_APP_SECRET=your_app_secret_here
```

**Railway:** Add the same variables in your backend service → Variables tab.

## 5. Test the OAuth Flow

1. Start your backend
2. Login to Strobee → Connect → Meta Ads → "Connect via OAuth"
3. Facebook login popup appears → approve permissions
4. Redirected back → short-lived token exchanged for 60-day long-lived token
5. Ad accounts auto-discovered → first account selected
6. Token encrypted → saved in DB

## OAuth Flow Diagram

```
User clicks "Connect Meta Ads"
    ↓
Frontend sends POST /api/integrations/meta/connect
    ↓
Backend generates OAuth URL:
    https://www.facebook.com/v21.0/dialog/oauth
    ?client_id=META_APP_ID
    &redirect_uri=https://api.strobee.in/api/meta/auth/callback
    &state=brand_id
    &scope=ads_management,ads_read
    ↓
User logs in to Facebook → approves permissions
    ↓
Facebook redirects to:
    https://api.strobee.in/api/meta/auth/callback?code=xxx&state=brand_id
    ↓
Backend exchanges code for short-lived token
    ↓
Exchanges short-lived → long-lived token (60 days)
    ↓
Fetches user's ad accounts → saves first account_id
    ↓
Token encrypted → saved in integrations table
    ↓
Done! Strobee can now fetch ad spend, ROAS, campaigns.
```

## Token Lifecycle

```
Day 0:   User connects → 60-day long-lived token saved
Day 55:  Cron checks token_expiry → refreshes via exchange_token()
Day 60:  If refresh failed → token expires → status shows "expired"
         User needs to re-connect
```

The cron in `service/cron/sync.py` handles automatic refresh every 6 hours.

## Data Fetched

| Metric | API Endpoint |
|---|---|
| Account spend, impressions, clicks, CTR, CPC, CPM | `/act_{id}/insights` |
| Campaign-level breakdown (paginated, all campaigns) | `/act_{id}/insights?level=campaign` |
| Purchases + purchase value (ROAS) | Extracted from `actions` field |
| Ad accounts list | `/me/adaccounts` |

## Notes

- Long-lived tokens last **60 days** — auto-refreshed by cron
- Token stored encrypted (Fernet AES-128)
- Token sent via `Authorization: Bearer` header (not query params)
- Campaign pagination fetches **all** campaigns (no 50-limit cap)
- API version: `v21.0`
- Development mode: only works with your own Facebook account
- Live mode: works with any user (requires App Review for `ads_read` permission)
