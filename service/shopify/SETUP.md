# Shopify Integration Setup

## 1. Create a Shopify Partners Account (free)

1. Go to [partners.shopify.com](https://partners.shopify.com)
2. Sign up — no credit card, completely free
3. You now have access to create apps and development stores

## 2. Create the Strobee App

1. Partners dashboard → **Apps** → **Create app** → **Create app manually**
2. Fill in:
   - **App name:** Strobee
   - **App URL:** `https://api.strobee.in` (or your Railway URL before domain setup)
3. After creation, go to **App setup** → **URLs**:
   - **App URL:** `https://api.strobee.in`
   - **Allowed redirection URL(s):**
     ```
     https://api.strobee.in/api/shopify/auth/callback
     http://localhost:8001/api/shopify/auth/callback
     ```
     (add localhost for local development)
4. Go to **API credentials** tab:
   - Copy **Client ID** → set as `SHOPIFY_CLIENT_ID`
   - Copy **Client secret** → set as `SHOPIFY_CLIENT_SECRET`

## 3. Set Environment Variables

**Local (.env):**

```
SHOPIFY_CLIENT_ID=your_client_id_here
SHOPIFY_CLIENT_SECRET=your_client_secret_here
```

**Railway:** Add the same variables in your backend service → Variables tab.

## 4. Create a Development Store (for testing)

1. Partners dashboard → **Stores** → **Add store**
2. Select **Development store**
3. Store name: `strobee-test`
4. You get: `strobee-test.myshopify.com`
5. Add some test products and create test orders through the admin

## 5. Test the OAuth Flow

1. Start your backend (`poetry run uvicorn service.app:app --reload --port 8001`)
2. Login to Strobee
3. Go to Connect → Shopify → enter `strobee-test.myshopify.com`
4. Click "Connect via OAuth"
5. Shopify asks you to approve → click **Install app**
6. Redirects back to your app → token saved in DB (encrypted)

## OAuth Flow Diagram

```
User clicks "Connect Shopify"
    ↓
Frontend sends POST /api/integrations/shopify/connect
    { shop_domain: "mybrand.myshopify.com" }
    ↓
Backend generates OAuth URL using SHOPIFY_CLIENT_ID
    ↓
User redirected to:
    https://mybrand.myshopify.com/admin/oauth/authorize
    ?client_id=SHOPIFY_CLIENT_ID
    &scope=read_orders,read_products,read_customers,read_analytics
    &redirect_uri=https://api.strobee.in/api/shopify/auth/callback
    ↓
User clicks "Install" on Shopify
    ↓
Shopify redirects to:
    https://api.strobee.in/api/shopify/auth/callback?code=xxx&shop=mybrand.myshopify.com
    ↓
Backend exchanges code for permanent access token
    (using SHOPIFY_CLIENT_ID + SHOPIFY_CLIENT_SECRET)
    ↓
Token encrypted → saved in integrations table
    ↓
Done! Strobee can now fetch orders, products, customers.
```

## Scopes Requested

| Scope            | What it gives                                      |
| ---------------- | -------------------------------------------------- |
| `read_orders`    | Order history, revenue, refunds, COD/prepaid split |
| `read_products`  | Product catalog, inventory, pricing                |
| `read_customers` | Customer count, repeat rate, LTV                   |
| `read_analytics` | Store analytics (traffic, conversion)              |

## Notes

- Shopify access tokens are **permanent** — they never expire
- Token is encrypted at rest in the database (Fernet AES-128)
- Webhook registered automatically on connect for real-time cache invalidation
- API version used: `2024-01`
