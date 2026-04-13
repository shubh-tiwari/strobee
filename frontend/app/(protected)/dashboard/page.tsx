"use client";
import { useState } from "react";
import Link from "next/link";
import { useUnified } from "@/lib/hooks/useUnified";
import { formatINR, formatPct } from "@/lib/format";
import MetricCard from "@/components/MetricCard";
import AlertCard from "@/components/AlertCard";
import CampaignCard from "@/components/CampaignCard";
import ProviderRow from "@/components/ProviderRow";
import CityRow from "@/components/CityRow";
import PlatformTabs from "@/components/PlatformTabs";
import BrandProfileBanner from "@/components/BrandProfileBanner";

const TABS = ["Overview", "Shopify", "Meta Ads", "Google Ads", "Amazon", "Flipkart", "Q-Commerce", "Logistics"];

export default function DashboardPage() {
  const [days, setDays] = useState(30);
  const [tab, setTab] = useState("Overview");
  const { data, loading, error } = useUnified(days);

  if (loading) {
    return <div className="flex items-center justify-center h-full text-slate-400">Loading dashboard...</div>;
  }

  if (error) {
    return <div className="flex items-center justify-center h-full text-red-500 text-sm">{error}</div>;
  }

  if (!data) return null;

  const { metrics, alerts, snapshot } = data;

  return (
    <div className="h-full overflow-y-auto bg-slate-100">
      <BrandProfileBanner />
      {/* Top metrics */}
      <div className="bg-white border-b border-slate-200 px-6 py-4">
        <div className="flex items-center justify-between mb-3">
          <h1 className="text-lg font-bold text-slate-900">Dashboard</h1>
          <select value={days} onChange={(e) => setDays(Number(e.target.value))}
            className="text-xs border border-slate-200 rounded-lg px-2 py-1 bg-slate-50">
            <option value={7}>7 days</option>
            <option value={14}>14 days</option>
            <option value={30}>30 days</option>
            <option value={60}>60 days</option>
            <option value={90}>90 days</option>
          </select>
        </div>
        <div className="grid grid-cols-2 sm:grid-cols-3 lg:grid-cols-7 gap-3">
          <MetricCard label="Revenue" value={formatINR(metrics.total_revenue)} />
          <MetricCard label="ROAS (after RTO)" value={metrics.roas_after_rto?.toFixed(2) || "—"}
            positive={metrics.roas_after_rto ? metrics.roas_after_rto >= 2 : undefined} />
          <MetricCard
            label="Contribution ROAS"
            value={metrics.contribution_roas != null ? metrics.contribution_roas.toFixed(2) : "—"}
            positive={metrics.contribution_roas != null ? metrics.contribution_roas >= 1.5 : undefined}
          />
          <MetricCard label="True CAC" value={metrics.true_cac ? formatINR(metrics.true_cac) : "—"} />
          <MetricCard label="TACoS" value={formatPct(metrics.blended_tacos)}
            positive={metrics.blended_tacos ? metrics.blended_tacos <= 12 : undefined} />
          <MetricCard label="RTO Loss" value={formatINR(metrics.rto_loss)} positive={false} />
          <MetricCard label="Orders" value={metrics.total_orders.toLocaleString("en-IN")} />
        </div>
      </div>

      {/* Platform tabs */}
      <PlatformTabs tabs={TABS} active={tab} onChange={setTab} />

      <div className="p-6 max-w-6xl mx-auto">
        {/* Overview tab */}
        {tab === "Overview" && (
          <div className="space-y-4">
            <h2 className="text-sm font-bold text-slate-900">Alerts ({alerts.length})</h2>
            {alerts.length === 0 ? (
              <p className="text-xs text-slate-400">No issues detected — all metrics healthy.</p>
            ) : (
              <div className="grid gap-3">
                {alerts.map((a, i) => <AlertCard key={i} alert={a} />)}
              </div>
            )}
          </div>
        )}

        {/* Meta Ads tab */}
        {tab === "Meta Ads" && (
          <div>
            {snapshot.meta ? (
              <div className="space-y-3">
                <div className="grid grid-cols-3 gap-3 mb-4">
                  <MetricCard label="Meta Spend" value={formatINR(metrics.meta_spend)} />
                  <MetricCard label="ROAS" value={snapshot.meta.blended_roas?.toFixed(2) || "—"} />
                  <MetricCard label="Purchases" value={snapshot.meta.total_purchases?.toString() || "0"} />
                </div>
                <h3 className="text-sm font-bold text-slate-900">Campaigns</h3>
                <div className="grid gap-3">
                  {(snapshot.meta.campaigns || []).map((c: any, i: number) => (
                    <CampaignCard key={i} name={c.campaign_name} spend={c.spend} revenue={c.purchase_value}
                      roas={c.roas} purchases={c.purchases} />
                  ))}
                </div>
              </div>
            ) : (
              <NotConnected platform="Meta Ads" />
            )}
          </div>
        )}

        {/* Google Ads tab */}
        {tab === "Google Ads" && (
          <div>
            {snapshot.google ? (
              <div className="space-y-3">
                <div className="grid grid-cols-3 gap-3 mb-4">
                  <MetricCard label="Google Spend" value={formatINR(metrics.google_spend)} />
                  <MetricCard label="ROAS" value={snapshot.google.blended_roas?.toFixed(2) || "—"} />
                  <MetricCard label="Conversions" value={snapshot.google.total_conversions?.toFixed(0) || "0"} />
                </div>
                <h3 className="text-sm font-bold text-slate-900">Campaigns</h3>
                <div className="grid gap-3">
                  {(snapshot.google.campaigns || []).map((c: any, i: number) => (
                    <CampaignCard key={i} name={c.campaign_name} spend={c.spend} roas={c.roas} purchases={c.conversions} />
                  ))}
                </div>
              </div>
            ) : (
              <NotConnected platform="Google Ads" />
            )}
          </div>
        )}

        {/* Shopify tab */}
        {tab === "Shopify" && (
          <div>
            {snapshot.shopify ? (
              <div className="space-y-4">
                <div className="grid grid-cols-3 gap-3">
                  <MetricCard label="Revenue" value={formatINR(snapshot.shopify.order_summary?.total_revenue || 0)} />
                  <MetricCard label="AOV" value={formatINR(snapshot.shopify.order_summary?.avg_order_value || 0)} />
                  <MetricCard label="Return Rate" value={formatPct(snapshot.shopify.order_summary?.return_rate)}
                    positive={snapshot.shopify.order_summary?.return_rate < 10} />
                </div>
                {snapshot.shopify.top_skus?.length > 0 && (
                  <>
                    <h3 className="text-sm font-bold text-slate-900">Top SKUs</h3>
                    <div className="grid gap-2">
                      {snapshot.shopify.top_skus.slice(0, 10).map((sku: any, i: number) => (
                        <div key={i} className="bg-white rounded-xl border border-slate-200 px-4 py-3 flex items-center justify-between">
                          <div className="text-sm font-semibold text-slate-900">{sku.product_title}</div>
                          <div className="flex gap-4 text-xs text-slate-600">
                            <span className="font-bold text-indigo-600">{formatINR(sku.revenue)}</span>
                            <span>{sku.units_sold} units</span>
                            <span className={sku.return_rate > 15 ? "text-red-600 font-bold" : ""}>
                              {sku.return_rate?.toFixed(1)}% returns
                            </span>
                          </div>
                        </div>
                      ))}
                    </div>
                  </>
                )}
              </div>
            ) : (
              <NotConnected platform="Shopify" />
            )}
          </div>
        )}

        {/* Amazon tab */}
        {tab === "Amazon" && (
          <div>
            {snapshot.amazon ? (
              <div className="space-y-3">
                <div className="grid grid-cols-3 gap-3 mb-4">
                  <MetricCard label="Revenue" value={formatINR(snapshot.amazon.order_summary?.total_revenue || 0)} />
                  <MetricCard label="ACoS" value={formatPct(snapshot.amazon.blended_acos)} />
                  <MetricCard label="TACoS" value={formatPct(snapshot.amazon.blended_tacos)} />
                </div>
              </div>
            ) : (
              <NotConnected platform="Amazon" />
            )}
          </div>
        )}

        {/* Flipkart tab */}
        {tab === "Flipkart" && (
          <div>
            {snapshot.flipkart ? (
              <div className="space-y-3">
                <div className="grid grid-cols-3 gap-3 mb-4">
                  <MetricCard label="Revenue" value={formatINR(snapshot.flipkart.order_summary?.total_revenue || 0)} />
                  <MetricCard label="Return Rate" value={formatPct(snapshot.flipkart.order_summary?.return_rate)} />
                  <MetricCard label="Ad ROAS" value={snapshot.flipkart.blended_roas?.toFixed(2) || "—"} />
                </div>
              </div>
            ) : (
              <NotConnected platform="Flipkart" />
            )}
          </div>
        )}

        {/* Q-Commerce tab */}
        {tab === "Q-Commerce" && (
          <div className="space-y-6">
            {snapshot.zepto ? (
              <div>
                <h3 className="text-sm font-bold text-slate-900 mb-2">Zepto</h3>
                <div className="grid grid-cols-3 gap-3">
                  <MetricCard label="Revenue" value={formatINR(snapshot.zepto.total_revenue)} />
                  <MetricCard label="Orders" value={snapshot.zepto.total_orders?.toString() || "0"} />
                  <MetricCard label="ROAS" value={snapshot.zepto.blended_roas?.toFixed(2) || "—"} />
                </div>
              </div>
            ) : (
              <NotConnected platform="Zepto" />
            )}
            {snapshot.blinkit ? (
              <div>
                <h3 className="text-sm font-bold text-slate-900 mb-2">Blinkit</h3>
                <div className="grid grid-cols-3 gap-3">
                  <MetricCard label="Revenue" value={formatINR(snapshot.blinkit.total_revenue)} />
                  <MetricCard label="Orders" value={snapshot.blinkit.total_orders?.toString() || "0"} />
                  <MetricCard label="ROAS" value={snapshot.blinkit.blended_roas?.toFixed(2) || "—"} />
                </div>
              </div>
            ) : (
              <NotConnected platform="Blinkit" />
            )}
          </div>
        )}

        {/* Logistics tab */}
        {tab === "Logistics" && (
          <div className="space-y-6">
            {snapshot.logistics ? (
              <>
                <div className="grid grid-cols-3 gap-3">
                  <MetricCard label="Shipments" value={snapshot.logistics.total_shipments?.toLocaleString() || "0"} />
                  <MetricCard label="Delivery Rate" value={formatPct(snapshot.logistics.overall_delivery_rate)}
                    positive={snapshot.logistics.overall_delivery_rate > 85} />
                  <MetricCard label="RTO Rate" value={formatPct(snapshot.logistics.overall_rto_rate)}
                    positive={snapshot.logistics.overall_rto_rate < 15} />
                </div>

                {metrics.provider_efficiency.length > 0 && (
                  <>
                    <h3 className="text-sm font-bold text-slate-900">Provider Ranking</h3>
                    <div className="grid gap-2">
                      {metrics.provider_efficiency.map((p, i) => <ProviderRow key={i} provider={p} />)}
                    </div>
                  </>
                )}

                {metrics.city_profitability.length > 0 && (
                  <>
                    <h3 className="text-sm font-bold text-slate-900">City Profitability</h3>
                    <div className="grid gap-2">
                      {metrics.city_profitability.slice(0, 15).map((c, i) => <CityRow key={i} city={c} />)}
                    </div>
                  </>
                )}
              </>
            ) : (
              <NotConnected platform="Logistics" />
            )}
          </div>
        )}
      </div>
    </div>
  );
}

function NotConnected({ platform }: { platform: string }) {
  return (
    <div className="bg-white rounded-xl border border-dashed border-slate-300 p-8 text-center">
      <div className="text-slate-400 text-sm mb-2">
        {platform} is not connected
      </div>
      <Link href="/connect" className="text-indigo-500 text-xs font-semibold hover:underline">
        Connect {platform} →
      </Link>
    </div>
  );
}
