export interface PlatformMeta {
  name: string;
  color: string;
  icon: string; // emoji fallback
  type: "oauth" | "api_key" | "csv_upload" | "credentials";
}

export const PLATFORMS: Record<string, PlatformMeta> = {
  shopify: { name: "Shopify", color: "#96bf48", icon: "🛍️", type: "oauth" },
  meta: { name: "Meta Ads", color: "#1877f2", icon: "📣", type: "oauth" },
  google: { name: "Google Ads", color: "#4285f4", icon: "🔍", type: "oauth" },
  amazon: { name: "Amazon", color: "#ff9900", icon: "📦", type: "credentials" },
  flipkart: { name: "Flipkart", color: "#2874f0", icon: "🛒", type: "credentials" },
  shiprocket: { name: "Shiprocket", color: "#7c3aed", icon: "🚚", type: "credentials" },
  delhivery: { name: "Delhivery", color: "#e11d48", icon: "🚚", type: "api_key" },
  xpressbees: { name: "XpressBees", color: "#f59e0b", icon: "🚚", type: "api_key" },
  bluedart: { name: "BlueDart", color: "#1e40af", icon: "🚚", type: "api_key" },
  ecom_express: { name: "Ecom Express", color: "#059669", icon: "🚚", type: "api_key" },
  dtdc: { name: "DTDC", color: "#dc2626", icon: "🚚", type: "api_key" },
  shadowfax: { name: "Shadowfax", color: "#6366f1", icon: "🚚", type: "api_key" },
  zepto: { name: "Zepto", color: "#7c3aed", icon: "⚡", type: "csv_upload" },
  blinkit: { name: "Blinkit", color: "#f59e0b", icon: "⚡", type: "csv_upload" },
  instamart: { name: "Instamart", color: "#ff5200", icon: "⚡", type: "csv_upload" },
};

export const SUGGESTED_QUESTIONS = [
  "Why did my ROAS drop this month?",
  "Which campaign should I pause?",
  "Best product to push this season?",
  "Is my CAC healthy for my category?",
  "Should I increase budget this week?",
  "Mera COD return rate zyada hai — kya karun?",
];
