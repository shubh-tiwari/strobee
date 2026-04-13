"use client";
import MetricCard from "./MetricCard";
import { formatINR, formatPct } from "@/lib/format";
import type { DerivedMetrics } from "@/lib/types";

interface Props {
  metrics: DerivedMetrics | null;
}

export default function MetricsStrip({ metrics }: Props) {
  if (!metrics) return null;

  return (
    <div className="flex gap-2 overflow-x-auto px-4 py-3 bg-slate-50 border-b border-slate-200">
      <MetricCard
        label="Revenue"
        value={formatINR(metrics.total_revenue)}
        tooltip="Total revenue across all connected platforms (Shopify, Amazon, Flipkart, etc.) for this period."
      />
      <MetricCard
        label="ROAS (after RTO)"
        value={metrics.roas_after_rto?.toFixed(2) || "—"}
        positive={metrics.roas_after_rto ? metrics.roas_after_rto >= 2 : undefined}
        tooltip="Return on Ad Spend after subtracting RTO shipping losses. Does NOT account for COGS, payment fees, or coupons — so this is an upper bound, not profit. Below 2.0 here already signals likely losses."
      />
      <MetricCard
        label="Contribution ROAS"
        value={
          metrics.contribution_roas != null
            ? metrics.contribution_roas.toFixed(2)
            : "—"
        }
        positive={
          metrics.contribution_roas != null
            ? metrics.contribution_roas >= 1.5
            : undefined
        }
        tooltip={
          metrics.contribution_roas != null
            ? `Gross profit per ₹1 of ad spend, after COGS at ${metrics.gross_margin_used_pct}% margin. Below 1.0 = losing money on each ad rupee; 1.5+ is healthy.`
            : "Set your gross margin % in Settings → Brand Profile to unlock this profit-grade ROAS."
        }
      />
      <MetricCard
        label="True CAC"
        value={metrics.true_cac ? formatINR(metrics.true_cac) : "—"}
        tooltip="Cost to acquire one customer, including ad spend AND logistics costs. Lower is better."
      />
      <MetricCard
        label="TACoS"
        value={formatPct(metrics.blended_tacos)}
        positive={metrics.blended_tacos ? metrics.blended_tacos <= 12 : undefined}
        tooltip="Total Ad Cost of Sale — what % of your revenue goes to ads across all platforms. Healthy range: 8-12%."
      />
      <MetricCard
        label="RTO Loss"
        value={formatINR(metrics.rto_loss)}
        positive={false}
        tooltip="Money lost to Return-to-Origin shipments — you pay forward + return shipping on orders that come back. Reducing COD orders helps."
      />
      <MetricCard
        label="Orders"
        value={metrics.total_orders.toLocaleString("en-IN")}
        tooltip="Total orders across all connected sales channels for this period."
      />
    </div>
  );
}
