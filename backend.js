// ============================================================
// Strobee — Backend API
// Stack: Node.js + Express + PostgreSQL + Redis
// Run: npm install, set .env, then node server.js
// ============================================================

// ── package.json deps ────────────────────────────────────────
// npm install express axios pg redis dotenv multer csv-parser
// npm install @anthropic-ai/sdk node-cron bull
// ============================================================

import express from "express";
import axios from "axios";
import pg from "pg";
import { createClient } from "redis";
import Anthropic from "@anthropic-ai/sdk";
import multer from "multer";
import csv from "csv-parser";
import fs from "fs";
import cron from "node-cron";
import crypto from "crypto";

const app = express();
app.use(express.json());

// ── Env vars (.env file) ─────────────────────────────────────
// SHOPIFY_CLIENT_ID, SHOPIFY_CLIENT_SECRET
// META_APP_ID, META_APP_SECRET
// GOOGLE_CLIENT_ID, GOOGLE_CLIENT_SECRET
// SHIPROCKET_EMAIL, SHIPROCKET_PASSWORD
// CLICKPOST_KEY, DELHIVERY_TOKEN
// ANTHROPIC_API_KEY
// DATABASE_URL, REDIS_URL
// APP_URL (your server's public URL)
// ============================================================

const db = new pg.Pool({ connectionString: process.env.DATABASE_URL });
const redis = createClient({ url: process.env.REDIS_URL });
const anthropic = new Anthropic({ apiKey: process.env.ANTHROPIC_API_KEY });
const upload = multer({ dest: "uploads/" });

await redis.connect();

// ============================================================
//  DATABASE SCHEMA
// ============================================================
await db.query(`
  CREATE TABLE IF NOT EXISTS brands (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    name TEXT NOT NULL,
    email TEXT UNIQUE NOT NULL,
    created_at TIMESTAMPTZ DEFAULT NOW()
  );

  CREATE TABLE IF NOT EXISTS integrations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    brand_id UUID REFERENCES brands(id) ON DELETE CASCADE,
    platform TEXT NOT NULL,          -- 'shopify'|'meta'|'google'|'shiprocket'|'clickpost'|'blinkit'|'zepto'
    access_token TEXT,
    refresh_token TEXT,
    shop_domain TEXT,                -- shopify only
    account_id TEXT,                 -- meta/google ad account id
    token_expiry TIMESTAMPTZ,
    meta JSONB DEFAULT '{}',
    connected_at TIMESTAMPTZ DEFAULT NOW(),
    UNIQUE(brand_id, platform)
  );

  CREATE TABLE IF NOT EXISTS snapshots (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    brand_id UUID REFERENCES brands(id) ON DELETE CASCADE,
    platform TEXT NOT NULL,
    data JSONB NOT NULL,
    fetched_at TIMESTAMPTZ DEFAULT NOW()
  );

  CREATE TABLE IF NOT EXISTS conversations (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    brand_id UUID REFERENCES brands(id) ON DELETE CASCADE,
    messages JSONB DEFAULT '[]',
    updated_at TIMESTAMPTZ DEFAULT NOW()
  );

  CREATE TABLE IF NOT EXISTS csv_uploads (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    brand_id UUID REFERENCES brands(id) ON DELETE CASCADE,
    platform TEXT NOT NULL,          -- 'blinkit'|'zepto'|'instamart'
    filename TEXT,
    parsed_data JSONB,
    uploaded_at TIMESTAMPTZ DEFAULT NOW()
  );
`);

// ============================================================
//  HELPERS
// ============================================================
const cache = async (key, ttlSeconds, fn) => {
  const cached = await redis.get(key);
  if (cached) return JSON.parse(cached);
  const result = await fn();
  await redis.setEx(key, ttlSeconds, JSON.stringify(result));
  return result;
};

const getIntegration = async (brandId, platform) => {
  const { rows } = await db.query(
    "SELECT * FROM integrations WHERE brand_id=$1 AND platform=$2",
    [brandId, platform]
  );
  return rows[0] || null;
};

const saveSnapshot = async (brandId, platform, data) => {
  await db.query(
    "INSERT INTO snapshots(brand_id,platform,data) VALUES($1,$2,$3)",
    [brandId, platform, JSON.stringify(data)]
  );
};

const latestSnapshot = async (brandId, platform) => {
  const { rows } = await db.query(
    "SELECT data FROM snapshots WHERE brand_id=$1 AND platform=$2 ORDER BY fetched_at DESC LIMIT 1",
    [brandId, platform]
  );
  return rows[0]?.data || null;
};

// ============================================================
//  1. SHOPIFY INTEGRATION
// ============================================================

// Step 1: Redirect brand to Shopify OAuth
app.get("/auth/shopify", (req, res) => {
  const { shop, brand_id } = req.query;
  const state = Buffer.from(JSON.stringify({ brand_id })).toString("base64");
  const scopes = "read_orders,read_products,read_customers,read_analytics";
  const redirect = `${process.env.APP_URL}/auth/shopify/callback`;
  const url = `https://${shop}/admin/oauth/authorize?client_id=${process.env.SHOPIFY_CLIENT_ID}&scope=${scopes}&redirect_uri=${redirect}&state=${state}`;
  res.redirect(url);
});

// Step 2: Handle OAuth callback — exchange code for token
app.get("/auth/shopify/callback", async (req, res) => {
  const { code, shop, state } = req.query;
  const { brand_id } = JSON.parse(Buffer.from(state, "base64").toString());

  const { data } = await axios.post(`https://${shop}/admin/oauth/access_token`, {
    client_id: process.env.SHOPIFY_CLIENT_ID,
    client_secret: process.env.SHOPIFY_CLIENT_SECRET,
    code,
  });

  await db.query(
    `INSERT INTO integrations(brand_id,platform,access_token,shop_domain)
     VALUES($1,'shopify',$2,$3)
     ON CONFLICT(brand_id,platform) DO UPDATE SET access_token=$2, shop_domain=$3`,
    [brand_id, data.access_token, shop]
  );

  res.json({ success: true, message: "Shopify connected" });
});

// Step 3: Fetch Shopify data (orders, revenue, SKUs, returns)
app.get("/api/:brandId/shopify", async (req, res) => {
  const { brandId } = req.params;
  const { days = 30 } = req.query;

  const integration = await getIntegration(brandId, "shopify");
  if (!integration) return res.status(404).json({ error: "Shopify not connected" });

  const { access_token: token, shop_domain: shop } = integration;
  const since = new Date(Date.now() - days * 86400000).toISOString();

  const data = await cache(`shopify:${brandId}:${days}`, 3600, async () => {
    const headers = { "X-Shopify-Access-Token": token };
    const base = `https://${shop}/admin/api/2024-01`;

    // Fetch orders, products in parallel
    const [ordersRes, productsRes] = await Promise.all([
      axios.get(`${base}/orders.json?status=any&created_at_min=${since}&limit=250`, { headers }),
      axios.get(`${base}/products.json?limit=250`, { headers }),
    ]);

    const orders = ordersRes.data.orders;
    const products = productsRes.data.products;

    // Aggregate metrics
    const delivered = orders.filter(o => o.fulfillment_status === "fulfilled");
    const returned = orders.filter(o => o.financial_status === "refunded");
    const revenue = delivered.reduce((s, o) => s + parseFloat(o.total_price), 0);
    const prepaid = orders.filter(o => o.payment_gateway !== "cash_on_delivery").length;
    const cod = orders.filter(o => o.payment_gateway === "cash_on_delivery").length;

    // SKU breakdown
    const skuMap = {};
    for (const o of delivered) {
      for (const item of o.line_items) {
        if (!skuMap[item.title]) skuMap[item.title] = { revenue: 0, orders: 0 };
        skuMap[item.title].revenue += parseFloat(item.price) * item.quantity;
        skuMap[item.title].orders += item.quantity;
      }
    }
    const topSkus = Object.entries(skuMap)
      .sort((a, b) => b[1].revenue - a[1].revenue)
      .slice(0, 10)
      .map(([name, d]) => ({ name, ...d }));

    // City breakdown
    const cityMap = {};
    for (const o of delivered) {
      const city = o.shipping_address?.city || "Unknown";
      if (!cityMap[city]) cityMap[city] = { orders: 0, revenue: 0 };
      cityMap[city].orders++;
      cityMap[city].revenue += parseFloat(o.total_price);
    }
    const cityBreakdown = Object.entries(cityMap)
      .sort((a, b) => b[1].revenue - a[1].revenue)
      .slice(0, 10)
      .map(([city, d]) => ({ city, ...d }));

    return {
      period: `Last ${days} days`,
      revenue: Math.round(revenue),
      orders: delivered.length,
      returns: returned.length,
      returnRate: `${((returned.length / delivered.length) * 100).toFixed(1)}%`,
      avgOrderValue: Math.round(revenue / delivered.length),
      prepaidOrders: prepaid,
      codOrders: cod,
      topSkus,
      cityBreakdown,
      totalProducts: products.length,
    };
  });

  await saveSnapshot(brandId, "shopify", data);
  res.json(data);
});

// ============================================================
//  2. META ADS INTEGRATION
// ============================================================

app.get("/auth/meta", (req, res) => {
  const { brand_id } = req.query;
  const state = Buffer.from(JSON.stringify({ brand_id })).toString("base64");
  const scopes = "ads_read,ads_management,business_management,read_insights";
  const redirect = `${process.env.APP_URL}/auth/meta/callback`;
  const url = `https://www.facebook.com/v18.0/dialog/oauth?client_id=${process.env.META_APP_ID}&redirect_uri=${redirect}&scope=${scopes}&state=${state}`;
  res.redirect(url);
});

app.get("/auth/meta/callback", async (req, res) => {
  const { code, state } = req.query;
  const { brand_id } = JSON.parse(Buffer.from(state, "base64").toString());
  const redirect = `${process.env.APP_URL}/auth/meta/callback`;

  // Exchange code for short-lived token
  const { data: tokenData } = await axios.get(
    `https://graph.facebook.com/v18.0/oauth/access_token`,
    { params: { client_id: process.env.META_APP_ID, client_secret: process.env.META_APP_SECRET, redirect_uri: redirect, code } }
  );

  // Exchange for long-lived token (60 days)
  const { data: longToken } = await axios.get(
    `https://graph.facebook.com/v18.0/oauth/access_token`,
    { params: { grant_type: "fb_exchange_token", client_id: process.env.META_APP_ID, client_secret: process.env.META_APP_SECRET, fb_exchange_token: tokenData.access_token } }
  );

  // Get ad accounts
  const { data: accounts } = await axios.get(
    `https://graph.facebook.com/v18.0/me/adaccounts`,
    { params: { access_token: longToken.access_token, fields: "id,name,currency" } }
  );

  await db.query(
    `INSERT INTO integrations(brand_id,platform,access_token,account_id,token_expiry)
     VALUES($1,'meta',$2,$3,$4)
     ON CONFLICT(brand_id,platform) DO UPDATE SET access_token=$2, account_id=$3, token_expiry=$4`,
    [brand_id, longToken.access_token, accounts.data[0]?.id, new Date(Date.now() + 60 * 86400000)]
  );

  res.json({ success: true, accounts: accounts.data });
});

app.get("/api/:brandId/meta", async (req, res) => {
  const { brandId } = req.params;
  const { days = 30 } = req.query;

  const integration = await getIntegration(brandId, "meta");
  if (!integration) return res.status(404).json({ error: "Meta not connected" });

  const { access_token: token, account_id: accountId } = integration;
  const since = new Date(Date.now() - days * 86400000).toISOString().split("T")[0];
  const until = new Date().toISOString().split("T")[0];

  const data = await cache(`meta:${brandId}:${days}`, 3600, async () => {
    const base = `https://graph.facebook.com/v18.0`;

    // Account-level insights
    const { data: insights } = await axios.get(
      `${base}/${accountId}/insights`,
      { params: { access_token: token, time_range: JSON.stringify({ since, until }), fields: "spend,purchase_roas,cpc,cpm,ctr,actions,action_values,cost_per_action_type", level: "account" } }
    );

    // Campaign-level insights
    const { data: campaigns } = await axios.get(
      `${base}/${accountId}/campaigns`,
      { params: { access_token: token, fields: "id,name,status,objective", limit: 50 } }
    );

    const campaignInsights = await Promise.all(
      campaigns.data.filter(c => c.status === "ACTIVE").map(async (c) => {
        const { data: ci } = await axios.get(
          `${base}/${c.id}/insights`,
          { params: { access_token: token, time_range: JSON.stringify({ since, until }), fields: "spend,purchase_roas,cpc,cpm,ctr,actions,action_values,impressions,reach" } }
        );
        const i = ci.data?.[0] || {};
        const purchases = i.actions?.find(a => a.action_type === "purchase")?.value || 0;
        const purchaseValue = i.action_values?.find(a => a.action_type === "purchase")?.value || 0;
        return {
          id: c.id, name: c.name, status: c.status,
          spend: parseFloat(i.spend || 0),
          revenue: parseFloat(purchaseValue),
          roas: i.purchase_roas?.[0]?.value ? parseFloat(i.purchase_roas[0].value).toFixed(2) : 0,
          cac: purchases > 0 ? Math.round(parseFloat(i.spend) / purchases) : null,
          ctr: i.ctr, cpm: i.cpm, impressions: i.impressions,
        };
      })
    );

    const accountData = insights.data?.[0] || {};
    return {
      period: `Last ${days} days`,
      totalSpend: parseFloat(accountData.spend || 0),
      blendedROAS: accountData.purchase_roas?.[0]?.value || 0,
      ctr: accountData.ctr,
      cpm: accountData.cpm,
      campaigns: campaignInsights.sort((a, b) => b.spend - a.spend),
    };
  });

  await saveSnapshot(brandId, "meta", data);
  res.json(data);
});

// ============================================================
//  3. GOOGLE ADS INTEGRATION
// ============================================================

app.get("/auth/google", (req, res) => {
  const { brand_id } = req.query;
  const state = Buffer.from(JSON.stringify({ brand_id })).toString("base64");
  const scopes = "https://www.googleapis.com/auth/adwords";
  const redirect = `${process.env.APP_URL}/auth/google/callback`;
  const url = `https://accounts.google.com/o/oauth2/v2/auth?client_id=${process.env.GOOGLE_CLIENT_ID}&redirect_uri=${redirect}&scope=${scopes}&response_type=code&access_type=offline&prompt=consent&state=${state}`;
  res.redirect(url);
});

app.get("/auth/google/callback", async (req, res) => {
  const { code, state } = req.query;
  const { brand_id } = JSON.parse(Buffer.from(state, "base64").toString());
  const redirect = `${process.env.APP_URL}/auth/google/callback`;

  const { data } = await axios.post("https://oauth2.googleapis.com/token", {
    code, client_id: process.env.GOOGLE_CLIENT_ID,
    client_secret: process.env.GOOGLE_CLIENT_SECRET,
    redirect_uri: redirect, grant_type: "authorization_code",
  });

  await db.query(
    `INSERT INTO integrations(brand_id,platform,access_token,refresh_token,token_expiry)
     VALUES($1,'google',$2,$3,$4)
     ON CONFLICT(brand_id,platform) DO UPDATE SET access_token=$2, refresh_token=$3, token_expiry=$4`,
    [brand_id, data.access_token, data.refresh_token, new Date(Date.now() + data.expires_in * 1000)]
  );

  res.json({ success: true });
});

// Google token refresh helper
const refreshGoogleToken = async (brandId) => {
  const integration = await getIntegration(brandId, "google");
  if (!integration?.refresh_token) throw new Error("No refresh token");

  const { data } = await axios.post("https://oauth2.googleapis.com/token", {
    client_id: process.env.GOOGLE_CLIENT_ID,
    client_secret: process.env.GOOGLE_CLIENT_SECRET,
    refresh_token: integration.refresh_token,
    grant_type: "refresh_token",
  });

  await db.query(
    "UPDATE integrations SET access_token=$1, token_expiry=$2 WHERE brand_id=$3 AND platform='google'",
    [data.access_token, new Date(Date.now() + data.expires_in * 1000), brandId]
  );

  return data.access_token;
};

app.get("/api/:brandId/google", async (req, res) => {
  const { brandId } = req.params;
  const { days = 30 } = req.query;

  const integration = await getIntegration(brandId, "google");
  if (!integration) return res.status(404).json({ error: "Google Ads not connected" });

  // Auto-refresh token if expired
  let token = integration.access_token;
  if (new Date(integration.token_expiry) < new Date()) {
    token = await refreshGoogleToken(brandId);
  }

  const data = await cache(`google:${brandId}:${days}`, 3600, async () => {
    const since = new Date(Date.now() - days * 86400000).toISOString().split("T")[0].replace(/-/g, "");
    const until = new Date().toISOString().split("T")[0].replace(/-/g, "");

    // Google Ads uses GAQL (Google Ads Query Language) via REST
    const customerId = integration.account_id;
    const headers = {
      Authorization: `Bearer ${token}`,
      "developer-token": process.env.GOOGLE_DEVELOPER_TOKEN,
    };

    // Campaign performance query
    const campaignQuery = `
      SELECT campaign.id, campaign.name, campaign.status, campaign.advertising_channel_type,
        metrics.cost_micros, metrics.conversions, metrics.conversions_value,
        metrics.impressions, metrics.clicks, metrics.ctr, metrics.average_cpc
      FROM campaign
      WHERE segments.date BETWEEN '${since}' AND '${until}'
        AND campaign.status = 'ENABLED'
    `;

    const { data: campaignRes } = await axios.post(
      `https://googleads.googleapis.com/v14/customers/${customerId}/googleAds:searchStream`,
      { query: campaignQuery },
      { headers }
    );

    // Keyword performance query
    const keywordQuery = `
      SELECT ad_group_criterion.keyword.text, metrics.clicks,
        metrics.conversions, metrics.cost_micros, metrics.average_cpc
      FROM keyword_view
      WHERE segments.date BETWEEN '${since}' AND '${until}'
      ORDER BY metrics.conversions DESC LIMIT 20
    `;

    const { data: kwRes } = await axios.post(
      `https://googleads.googleapis.com/v14/customers/${customerId}/googleAds:searchStream`,
      { query: keywordQuery },
      { headers }
    );

    const campaigns = (campaignRes || []).map(row => {
      const m = row.metrics;
      const spend = (m.cost_micros || 0) / 1e6;
      return {
        id: row.campaign.id,
        name: row.campaign.name,
        type: row.campaign.advertising_channel_type,
        spend: Math.round(spend),
        revenue: Math.round(m.conversions_value || 0),
        roas: spend > 0 ? ((m.conversions_value || 0) / spend).toFixed(2) : 0,
        conversions: Math.round(m.conversions || 0),
        cac: m.conversions > 0 ? Math.round(spend / m.conversions) : null,
        impressions: m.impressions,
        clicks: m.clicks,
        ctr: m.ctr,
        avgCpc: Math.round((m.average_cpc || 0) / 1e6),
      };
    });

    const topKeywords = (kwRes || []).map(row => ({
      keyword: row.ad_group_criterion.keyword.text,
      clicks: row.metrics.clicks,
      conversions: Math.round(row.metrics.conversions || 0),
      cpc: Math.round((row.metrics.average_cpc || 0) / 1e6),
    }));

    const totalSpend = campaigns.reduce((s, c) => s + c.spend, 0);
    const totalRevenue = campaigns.reduce((s, c) => s + c.revenue, 0);

    return {
      period: `Last ${days} days`,
      totalSpend, totalRevenue,
      blendedROAS: totalSpend > 0 ? (totalRevenue / totalSpend).toFixed(2) : 0,
      campaigns: campaigns.sort((a, b) => b.spend - a.spend),
      topKeywords,
    };
  });

  await saveSnapshot(brandId, "google", data);
  res.json(data);
});

// ============================================================
//  4. SHIPROCKET INTEGRATION
// ============================================================

// Shiprocket uses email/password auth (not OAuth)
app.post("/auth/shiprocket", async (req, res) => {
  const { brand_id, email, password } = req.body;

  const { data } = await axios.post("https://apiv2.shiprocket.in/v1/external/auth/login", { email, password });
  const token = data.token; // JWT, valid 10 days

  await db.query(
    `INSERT INTO integrations(brand_id,platform,access_token,token_expiry,meta)
     VALUES($1,'shiprocket',$2,$3,$4)
     ON CONFLICT(brand_id,platform) DO UPDATE SET access_token=$2, token_expiry=$3`,
    [brand_id, token, new Date(Date.now() + 10 * 86400000), JSON.stringify({ email })]
  );

  res.json({ success: true });
});

app.get("/api/:brandId/logistics", async (req, res) => {
  const { brandId } = req.params;
  const { days = 30 } = req.query;

  const integration = await getIntegration(brandId, "shiprocket");
  if (!integration) return res.status(404).json({ error: "Shiprocket not connected" });

  const token = integration.access_token;
  const headers = { Authorization: `Bearer ${token}` };
  const from = new Date(Date.now() - days * 86400000).toISOString().split("T")[0];
  const to = new Date().toISOString().split("T")[0];

  const data = await cache(`shiprocket:${brandId}:${days}`, 3600, async () => {
    // Shipments with status
    const { data: shipmentsRes } = await axios.get(
      `https://apiv2.shiprocket.in/v1/external/shipments?from=${from}&to=${to}&per_page=500`,
      { headers }
    );
    const shipments = shipmentsRes.data || [];

    // Aggregate stats
    const total = shipments.length;
    const delivered = shipments.filter(s => s.status === "DELIVERED");
    const rto = shipments.filter(s => s.status === "RTO");
    const inTransit = shipments.filter(s => !["DELIVERED", "RTO", "CANCELLED"].includes(s.status));

    const cod = shipments.filter(s => s.payment_method === "COD");
    const prepaid = shipments.filter(s => s.payment_method !== "COD");
    const rtoCod = rto.filter(s => s.payment_method === "COD");
    const rtoPrepaid = rto.filter(s => s.payment_method !== "COD");

    // Courier breakdown
    const courierMap = {};
    for (const s of shipments) {
      const name = s.courier_name || "Unknown";
      if (!courierMap[name]) courierMap[name] = { total: 0, rto: 0, delivered: 0 };
      courierMap[name].total++;
      if (s.status === "DELIVERED") courierMap[name].delivered++;
      if (s.status === "RTO") courierMap[name].rto++;
    }
    const courierBreakdown = Object.entries(courierMap)
      .map(([name, d]) => ({
        name, shipments: d.total,
        deliveryRate: `${Math.round((d.delivered / d.total) * 100)}%`,
        rtoRate: `${Math.round((d.rto / d.total) * 100)}%`,
        rtoRaw: d.rto / d.total,
      }))
      .sort((a, b) => a.rtoRaw - b.rtoRaw);

    // City breakdown
    const cityMap = {};
    for (const s of shipments) {
      const city = s.customer_city || "Unknown";
      if (!cityMap[city]) cityMap[city] = { total: 0, rto: 0, delivered: 0 };
      cityMap[city].total++;
      if (s.status === "DELIVERED") cityMap[city].delivered++;
      if (s.status === "RTO") cityMap[city].rto++;
    }
    const cityBreakdown = Object.entries(cityMap)
      .sort((a, b) => b[1].total - a[1].total)
      .slice(0, 10)
      .map(([city, d]) => ({
        city, shipments: d.total,
        deliveryRate: `${Math.round((d.delivered / d.total) * 100)}%`,
        rtoRate: `${Math.round((d.rto / d.total) * 100)}%`,
      }));

    const avgShippingCost = shipments.reduce((s, sh) => s + (parseFloat(sh.freight_charges) || 0), 0) / total;

    return {
      period: `Last ${days} days`,
      totalShipments: total,
      delivered: delivered.length,
      deliveredPct: `${Math.round((delivered.length / total) * 100)}%`,
      rto: rto.length,
      rtoPct: `${Math.round((rto.length / total) * 100)}%`,
      inTransit: inTransit.length,
      cod: cod.length,
      prepaid: prepaid.length,
      rtoCOD: rtoCod.length,
      rtoCODPct: `${Math.round((rtoCod.length / cod.length) * 100)}%`,
      rtoPrepaid: rtoPrepaid.length,
      rtoPrepaidPct: `${Math.round((rtoPrepaid.length / prepaid.length) * 100)}%`,
      avgShippingCost: Math.round(avgShippingCost),
      courierBreakdown,
      cityBreakdown,
    };
  });

  await saveSnapshot(brandId, "shiprocket", data);
  res.json(data);
});

// ClickPost alternative (enterprise brands)
app.post("/auth/clickpost", async (req, res) => {
  const { brand_id, api_key, username } = req.body;

  await db.query(
    `INSERT INTO integrations(brand_id,platform,access_token,meta)
     VALUES($1,'clickpost',$2,$3)
     ON CONFLICT(brand_id,platform) DO UPDATE SET access_token=$2, meta=$3`,
    [brand_id, api_key, JSON.stringify({ username })]
  );

  res.json({ success: true });
});

app.get("/api/:brandId/clickpost", async (req, res) => {
  const { brandId } = req.params;
  const { days = 30 } = req.query;

  const integration = await getIntegration(brandId, "clickpost");
  if (!integration) return res.status(404).json({ error: "ClickPost not connected" });

  const { access_token: apiKey, meta } = integration;
  const { username } = meta;
  const from = new Date(Date.now() - days * 86400000).toISOString().split("T")[0];

  const data = await cache(`clickpost:${brandId}:${days}`, 3600, async () => {
    const { data: res } = await axios.get(
      `https://api.clickpost.in/api/v2/order-list/`,
      { params: { username, key: apiKey, start_date: from, status: "all" } }
    );

    const orders = res.result || [];
    const rto = orders.filter(o => o.status_code === 9);
    const delivered = orders.filter(o => o.status_code === 6);

    const courierMap = {};
    for (const o of orders) {
      const cp = o.cp_name || "Unknown";
      if (!courierMap[cp]) courierMap[cp] = { total: 0, rto: 0 };
      courierMap[cp].total++;
      if (o.status_code === 9) courierMap[cp].rto++;
    }

    return {
      totalOrders: orders.length,
      delivered: delivered.length,
      rto: rto.length,
      rtoRate: `${Math.round((rto.length / orders.length) * 100)}%`,
      courierBreakdown: Object.entries(courierMap).map(([name, d]) => ({
        name, total: d.total,
        rtoRate: `${Math.round((d.rto / d.total) * 100)}%`,
      })),
    };
  });

  res.json(data);
});

// ============================================================
//  5. Q-COMMERCE — CSV UPLOAD (Blinkit / Zepto / Instamart)
// ============================================================
// These platforms don't have public APIs yet.
// Brands download weekly CSV from their brand portals
// and upload here. We parse + normalise the data.

const QCOMMERCE_COLUMN_MAP = {
  blinkit: {
    campaign: ["Campaign Name", "campaign_name"],
    spend: ["Amount Spent", "spend", "Cost"],
    impressions: ["Impressions", "impressions"],
    clicks: ["Clicks", "clicks"],
    orders: ["Orders", "Conversions", "orders"],
    revenue: ["Revenue", "GMV", "Sales Value"],
    sku: ["SKU", "Product Name", "product_name"],
    stock: ["Stock Status", "Inventory Status"],
  },
  zepto: {
    campaign: ["Ad Name", "Campaign", "campaign_name"],
    spend: ["Total Spend", "Spend (INR)", "spend"],
    impressions: ["Total Impressions", "Impressions"],
    clicks: ["Total Clicks", "Clicks"],
    orders: ["Total Orders", "Orders Placed"],
    revenue: ["Revenue Generated", "GMV"],
    sku: ["Product Name", "SKU Name"],
    stock: ["Availability", "Stock"],
  },
  instamart: {
    campaign: ["Campaign Name", "Ad Campaign"],
    spend: ["Spend", "Amount (INR)"],
    impressions: ["Impressions"],
    clicks: ["Clicks", "Total Clicks"],
    orders: ["Orders", "Total Orders"],
    revenue: ["Revenue", "Sales"],
    sku: ["Product", "Item Name"],
  },
};

const findColumn = (row, candidates) => {
  for (const col of candidates) {
    if (row[col] !== undefined) return row[col];
  }
  return null;
};

app.post("/api/:brandId/qcommerce/upload", upload.single("file"), async (req, res) => {
  const { brandId } = req.params;
  const { platform } = req.body; // 'blinkit' | 'zepto' | 'instamart'

  if (!req.file) return res.status(400).json({ error: "No file uploaded" });
  if (!QCOMMERCE_COLUMN_MAP[platform]) return res.status(400).json({ error: "Unknown platform" });

  const colMap = QCOMMERCE_COLUMN_MAP[platform];
  const rows = [];

  await new Promise((resolve, reject) => {
    fs.createReadStream(req.file.path)
      .pipe(csv())
      .on("data", (row) => rows.push(row))
      .on("end", resolve)
      .on("error", reject);
  });

  fs.unlinkSync(req.file.path); // cleanup

  // Normalise rows
  const campaigns = [];
  const skuMap = {};

  for (const row of rows) {
    const spend = parseFloat(findColumn(row, colMap.spend)) || 0;
    const revenue = parseFloat(findColumn(row, colMap.revenue)) || 0;
    const orders = parseInt(findColumn(row, colMap.orders)) || 0;
    const sku = findColumn(row, colMap.sku);
    const stock = findColumn(row, colMap.stock);

    if (sku) {
      if (!skuMap[sku]) skuMap[sku] = { orders: 0, revenue: 0, stockStatus: stock || "Unknown" };
      skuMap[sku].orders += orders;
      skuMap[sku].revenue += revenue;
    }

    campaigns.push({
      name: findColumn(row, colMap.campaign),
      spend,
      revenue,
      orders,
      impressions: parseInt(findColumn(row, colMap.impressions)) || 0,
      clicks: parseInt(findColumn(row, colMap.clicks)) || 0,
      roas: spend > 0 ? (revenue / spend).toFixed(2) : 0,
    });
  }

  const totalSpend = campaigns.reduce((s, c) => s + c.spend, 0);
  const totalRevenue = campaigns.reduce((s, c) => s + c.revenue, 0);
  const totalOrders = campaigns.reduce((s, c) => s + c.orders, 0);

  const parsedData = {
    platform,
    uploadedAt: new Date().toISOString(),
    totalSpend: Math.round(totalSpend),
    totalRevenue: Math.round(totalRevenue),
    totalOrders,
    blendedROAS: totalSpend > 0 ? (totalRevenue / totalSpend).toFixed(2) : 0,
    campaigns: campaigns.sort((a, b) => b.spend - a.spend),
    skuPerformance: Object.entries(skuMap)
      .map(([name, d]) => ({ name, ...d }))
      .sort((a, b) => b.revenue - a.revenue),
  };

  await db.query(
    "INSERT INTO csv_uploads(brand_id,platform,filename,parsed_data) VALUES($1,$2,$3,$4)",
    [brandId, platform, req.file.originalname, JSON.stringify(parsedData)]
  );

  res.json(parsedData);
});

app.get("/api/:brandId/qcommerce", async (req, res) => {
  const { brandId } = req.params;

  const { rows } = await db.query(
    `SELECT DISTINCT ON (platform) platform, parsed_data, uploaded_at
     FROM csv_uploads WHERE brand_id=$1
     ORDER BY platform, uploaded_at DESC`,
    [brandId]
  );

  const platforms = rows.map(r => ({
    platform: r.platform,
    lastUpdated: r.uploaded_at,
    ...r.parsed_data,
  }));

  const totalRevenue = platforms.reduce((s, p) => s + p.totalRevenue, 0);
  const totalSpend = platforms.reduce((s, p) => s + p.totalSpend, 0);

  res.json({
    platforms,
    summary: {
      totalRevenue,
      totalSpend,
      blendedROAS: totalSpend > 0 ? (totalRevenue / totalSpend).toFixed(2) : 0,
    },
  });
});

// ============================================================
//  6. UNIFIED DATA AGGREGATOR
//     Fetches all channels, builds context for LLM
// ============================================================
app.get("/api/:brandId/unified", async (req, res) => {
  const { brandId } = req.params;

  const [shopify, meta, google, logistics, qcommerce] = await Promise.allSettled([
    latestSnapshot(brandId, "shopify"),
    latestSnapshot(brandId, "meta"),
    latestSnapshot(brandId, "google"),
    latestSnapshot(brandId, "shiprocket"),
    (async () => {
      const { rows } = await db.query(
        "SELECT platform, parsed_data FROM csv_uploads WHERE brand_id=$1 ORDER BY uploaded_at DESC",
        [brandId]
      );
      return rows.map(r => ({ platform: r.platform, ...r.parsed_data }));
    })(),
  ]);

  res.json({
    shopify: shopify.value,
    meta: meta.value,
    google: google.value,
    logistics: logistics.value,
    qcommerce: qcommerce.value,
    connectedAt: new Date().toISOString(),
  });
});

// ============================================================
//  7. AI CHAT — Grounded in real data
// ============================================================
app.post("/api/:brandId/chat", async (req, res) => {
  const { brandId } = req.params;
  const { message } = req.body;

  // Load all brand data
  const [shopify, meta, google, logistics] = await Promise.all([
    latestSnapshot(brandId, "shopify"),
    latestSnapshot(brandId, "meta"),
    latestSnapshot(brandId, "google"),
    latestSnapshot(brandId, "shiprocket"),
  ]);

  const { rows: qcRows } = await db.query(
    "SELECT platform, parsed_data FROM csv_uploads WHERE brand_id=$1 ORDER BY uploaded_at DESC LIMIT 6",
    [brandId]
  );

  // Get conversation history
  const { rows: convRows } = await db.query(
    "SELECT messages FROM conversations WHERE brand_id=$1 ORDER BY updated_at DESC LIMIT 1",
    [brandId]
  );
  const history = convRows[0]?.messages || [];

  // Build dynamic system prompt from real data
  const systemPrompt = `You are Strobee — an AI growth co-pilot for an Indian D2C brand.
You have access to their LIVE data across all channels. Reason from this data — never guess numbers.

${shopify ? `SHOPIFY: Revenue ₹${shopify.revenue?.toLocaleString("en-IN")}, Orders ${shopify.orders}, Return Rate ${shopify.returnRate}, AOV ₹${shopify.avgOrderValue}
Top SKUs: ${shopify.topSkus?.slice(0, 5).map(s => `${s.name} (₹${s.revenue?.toLocaleString("en-IN")})`).join(", ")}` : "SHOPIFY: Not connected"}

${meta ? `META ADS: Spend ₹${meta.totalSpend?.toLocaleString("en-IN")}, ROAS ${meta.blendedROAS}, CTR ${meta.ctr}
Campaigns: ${meta.campaigns?.map(c => `${c.name} (ROAS ${c.roas}, CAC ₹${c.cac})`).join(" | ")}` : "META: Not connected"}

${google ? `GOOGLE ADS: Spend ₹${google.totalSpend?.toLocaleString("en-IN")}, ROAS ${google.blendedROAS}
Campaigns: ${google.campaigns?.map(c => `${c.name} [${c.type}] (ROAS ${c.roas})`).join(" | ")}` : "GOOGLE: Not connected"}

${logistics ? `LOGISTICS: ${logistics.totalShipments} shipments, Delivered ${logistics.deliveredPct}, RTO ${logistics.rtoPct}
COD RTO: ${logistics.rtoCODPct}, Prepaid RTO: ${logistics.rtoPrepaidPct}
Worst courier: ${logistics.courierBreakdown?.slice(-1)[0]?.name} (RTO ${logistics.courierBreakdown?.slice(-1)[0]?.rtoRate})` : "LOGISTICS: Not connected"}

${qcRows.length > 0 ? `Q-COMMERCE: ${qcRows.map(r => `${r.platform}: ROAS ${r.parsed_data.blendedROAS}, Orders ${r.parsed_data.totalOrders}`).join(" | ")}` : "Q-COMMERCE: No CSVs uploaded"}

India benchmarks: Skincare CAC ₹80-140, ROAS below 2.0 = pause, COD RTO above 25% = critical.
Be direct, cite exact numbers, speak like a co-founder not a consultant.`;

  // Stream response
  res.setHeader("Content-Type", "text/event-stream");
  res.setHeader("Cache-Control", "no-cache");

  const newHistory = [...history, { role: "user", content: message }];
  let fullReply = "";

  const stream = anthropic.messages.stream({
    model: "claude-sonnet-4-20250514",
    max_tokens: 1000,
    system: systemPrompt,
    messages: newHistory,
  });

  stream.on("text", (text) => {
    fullReply += text;
    res.write(`data: ${JSON.stringify({ text })}\n\n`);
  });

  stream.on("end", async () => {
    res.write(`data: [DONE]\n\n`);
    res.end();

    // Save conversation
    const updatedHistory = [...newHistory, { role: "assistant", content: fullReply }].slice(-20);
    await db.query(
      `INSERT INTO conversations(brand_id, messages) VALUES($1,$2)
       ON CONFLICT DO UPDATE SET messages=$2, updated_at=NOW()`,
      [brandId, JSON.stringify(updatedHistory)]
    );
  });

  stream.on("error", (err) => {
    res.write(`data: ${JSON.stringify({ error: err.message })}\n\n`);
    res.end();
  });
});

// ============================================================
//  8. BACKGROUND SYNC — auto-refresh all connected channels
//     Runs every 6 hours via cron
// ============================================================
cron.schedule("0 */6 * * *", async () => {
  console.log("Starting background sync for all brands...");

  const { rows: brands } = await db.query("SELECT DISTINCT brand_id FROM integrations");

  for (const { brand_id } of brands) {
    const integrations = await db.query(
      "SELECT platform FROM integrations WHERE brand_id=$1",
      [brand_id]
    );
    const platforms = integrations.rows.map(r => r.platform);

    // Invalidate caches so next fetch is fresh
    for (const platform of platforms) {
      await redis.del(`${platform}:${brand_id}:30`);
    }

    console.log(`Synced brand ${brand_id}: ${platforms.join(", ")}`);
  }
});

// ============================================================
//  9. WEBHOOKS — Shopify real-time order events
// ============================================================
app.post("/webhooks/shopify/orders", async (req, res) => {
  const hmac = req.headers["x-shopify-hmac-sha256"];
  const body = JSON.stringify(req.body);
  const hash = crypto
    .createHmac("sha256", process.env.SHOPIFY_CLIENT_SECRET)
    .update(body)
    .digest("base64");

  if (hash !== hmac) return res.status(401).send("Unauthorized");

  const order = req.body;
  const shopDomain = req.headers["x-shopify-shop-domain"];

  // Find brand by shop domain and invalidate cache
  const { rows } = await db.query(
    "SELECT brand_id FROM integrations WHERE shop_domain=$1 AND platform='shopify'",
    [shopDomain]
  );

  if (rows[0]) {
    await redis.del(`shopify:${rows[0].brand_id}:30`);
    console.log(`Cache invalidated for brand ${rows[0].brand_id} on new order ${order.id}`);
  }

  res.status(200).send("OK");
});

// ============================================================
//  10. INTEGRATION STATUS — which channels are connected
// ============================================================
app.get("/api/:brandId/status", async (req, res) => {
  const { brandId } = req.params;

  const { rows } = await db.query(
    "SELECT platform, connected_at, token_expiry FROM integrations WHERE brand_id=$1",
    [brandId]
  );

  const { rows: csvRows } = await db.query(
    "SELECT platform, uploaded_at FROM csv_uploads WHERE brand_id=$1 ORDER BY uploaded_at DESC",
    [brandId]
  );

  const connected = rows.reduce((acc, r) => {
    acc[r.platform] = {
      connected: true,
      connectedAt: r.connected_at,
      tokenExpiry: r.token_expiry,
      tokenExpired: r.token_expiry ? new Date(r.token_expiry) < new Date() : false,
    };
    return acc;
  }, {});

  const csvUploads = csvRows.reduce((acc, r) => {
    if (!acc[r.platform]) acc[r.platform] = { connected: true, type: "csv", lastUpload: r.uploaded_at };
    return acc;
  }, {});

  res.json({
    brandId,
    channels: {
      shopify: connected.shopify || { connected: false },
      meta: connected.meta || { connected: false },
      google: connected.google || { connected: false },
      shiprocket: connected.shiprocket || { connected: false },
      clickpost: connected.clickpost || { connected: false },
      blinkit: csvUploads.blinkit || { connected: false },
      zepto: csvUploads.zepto || { connected: false },
      instamart: csvUploads.instamart || { connected: false },
    },
  });
});

// ============================================================
app.listen(3000, () => console.log("Server running on port 3000"));