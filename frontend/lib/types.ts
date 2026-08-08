// ─── Auth ────────────────────────────────────────────────────────────────────

export interface TokenResponse {
  access_token: string;
  refresh_token: string;
  token_type: string;
}

// ─── Integrations ────────────────────────────────────────────────────────────

export interface Integration {
  platform: string;
  status: "connected" | "disconnected" | "expired";
  account_id?: string;
  shop_domain?: string;
  connected_at?: string;
  token_expiry?: string;
}

export interface AvailablePlatform {
  platform: string;
  type: "oauth" | "api_key" | "csv_upload" | "credentials";
}

export interface IntegrationsResponse {
  connected: Integration[];
  available: AvailablePlatform[];
}

export interface ConnectResponse {
  type: "oauth" | "connected";
  auth_url?: string;
  platform: string;
  expires_in_days?: number;
  note?: string;
}

// ─── Brand profile ───────────────────────────────────────────────────────────

export type BrandCategory =
  | "skincare" | "fashion" | "fmcg" | "electronics"
  | "wellness" | "supplements" | "home" | "other";

export type MarketTier = "metro" | "tier2" | "tier3" | "mixed";

export interface BrandProfile {
  name: string;
  email: string;
  category: BrandCategory | null;
  gross_margin_pct: number | null;
  primary_market_tier: MarketTier | null;
  profile_complete: boolean;
}

// ─── Metrics ─────────────────────────────────────────────────────────────────

export interface DerivedMetrics {
  total_ad_spend: number;
  total_revenue: number;
  total_orders: number;
  roas_after_rto: number | null;
  contribution_roas: number | null;
  gross_margin_used_pct: number | null;
  true_cac: number | null;
  blended_tacos: number | null;
  rto_loss: number;
  cod_profitability_impact: number | null;
  city_profitability: CityProfitability[];
  provider_efficiency: ProviderScore[];
  meta_spend: number;
  google_spend: number;
  amazon_ad_spend: number;
  flipkart_ad_spend: number;
  zepto_ad_spend: number;
  blinkit_ad_spend: number;
}

export interface CityProfitability {
  city: string;
  revenue: number;
  rto_rate: number;
  rto_loss: number;
  net_contribution: number;
}

export interface ProviderScore {
  provider: string;
  score: number;
  delivery_rate: number;
  rto_rate: number;
  avg_delivery_days: number;
  avg_cost: number;
  recommendation: "keep" | "reduce" | "switch";
}

// ─── Alerts ──────────────────────────────────────────────────────────────────

export interface Alert {
  severity: "critical" | "warning" | "info";
  category: string;
  title: string;
  detail: string;
  action: string;
}

// ─── Snapshot ────────────────────────────────────────────────────────────────

export interface UnifiedSnapshot {
  shopify?: any;
  meta?: any;
  google?: any;
  amazon?: any;
  flipkart?: any;
  zepto?: any;
  blinkit?: any;
  logistics?: any;
}

export interface UnifiedResponse {
  brand_id: string;
  period_days: number;
  snapshot: UnifiedSnapshot;
  metrics: DerivedMetrics;
  alerts: Alert[];
  integrations: Integration[];
}

// ─── Chat ────────────────────────────────────────────────────────────────────

export interface ChatMessage {
  role: "user" | "assistant";
  content: string;
  timestamp?: string;
}

export interface Conversation {
  id: string;
  message_count: number;
  updated_at: string;
  last_message: string | null;
}

export interface ChatSSEEvent {
  type: "conversation_id" | "alerts" | "model" | "text" | "error" | "done" | "task_action";
  id?: string;
  content?: string;
  count?: number;
  critical?: number;
  model?: string;
  // task_action — emitted when the chat agent creates/assigns/completes a Desk task
  action?: string; // created | assigned | done | dismissed
  title?: string;
  assignee?: string | null;
  schedule?: string | null;
}

export interface TaskAction {
  action: string;
  title: string;
  assignee?: string | null;
  schedule?: string | null;
}

// ─── Billing ────────────────────────────────────────────────────────────────

export interface PlanInfo {
  plan: string;
  chat_enabled: boolean;
  daily_limit: number;
  daily_used?: number;
  daily_remaining?: number;
  model_strategy: string;
  trial_days_left?: number;
  trial_expired?: boolean;
}

// ─── Reports ────────────────────────────────────────────────────────────────

export interface Report {
  id: string;
  period_start: string | null;
  period_end: string | null;
  sent_at: string | null;
  created_at: string | null;
}

export interface ReportSettings {
  enabled: boolean;
  frequency: string;
  extra_emails: string[];
}
