"use client";
import { useState, useEffect } from "react";
import { apiJSON } from "@/lib/api";
import { clearTokens } from "@/lib/auth";
import { usePlan } from "@/lib/hooks/usePlan";
import ConfirmDialog from "@/components/ConfirmDialog";
import type { BrandProfile, BrandCategory, MarketTier } from "@/lib/types";

// Margin bands — dropdown values are midpoints so the backend stores a usable int
// without making founders agonise over exact figures.
const MARGIN_OPTIONS: Array<{ label: string; value: number | "" }> = [
  { label: "I don't know yet", value: "" },
  { label: "Low (~15%) — commodities, discounted fashion", value: 15 },
  { label: "Average (~28%) — most D2C", value: 28 },
  { label: "Premium (~45%) — skincare, wellness", value: 45 },
  { label: "High (~65%) — niche premium, D2C supplements", value: 65 },
  { label: "Very high (~85%) — digital, extreme premium", value: 85 },
];

const CATEGORY_OPTIONS: Array<{ label: string; value: BrandCategory | "" }> = [
  { label: "—", value: "" },
  { label: "Skincare / Beauty", value: "skincare" },
  { label: "Fashion / Apparel", value: "fashion" },
  { label: "FMCG / Food", value: "fmcg" },
  { label: "Electronics / Gadgets", value: "electronics" },
  { label: "Wellness / Health", value: "wellness" },
  { label: "Supplements / Nutrition", value: "supplements" },
  { label: "Home / Lifestyle", value: "home" },
  { label: "Other", value: "other" },
];

const TIER_OPTIONS: Array<{ label: string; value: MarketTier | "" }> = [
  { label: "—", value: "" },
  { label: "Metros (Mumbai/Delhi/Bangalore/etc.)", value: "metro" },
  { label: "Tier 2 cities", value: "tier2" },
  { label: "Tier 3 / small towns", value: "tier3" },
  { label: "Mixed across tiers", value: "mixed" },
];

export default function SettingsPage() {
  const { plan } = usePlan();

  // Brand profile
  const [profile, setProfile] = useState<BrandProfile | null>(null);
  const [profileCategory, setProfileCategory] = useState<BrandCategory | "">("");
  const [profileMargin, setProfileMargin] = useState<number | "">("");
  const [profileTier, setProfileTier] = useState<MarketTier | "">("");
  const [profileSaved, setProfileSaved] = useState(false);

  // Report settings
  const [reportEnabled, setReportEnabled] = useState(true);
  const [reportFrequency, setReportFrequency] = useState("weekly");
  const [extraEmails, setExtraEmails] = useState("");
  const [reportSaved, setReportSaved] = useState(false);
  const [reportGenerating, setReportGenerating] = useState(false);
  const [reportGenerateStatus, setReportGenerateStatus] = useState<string>("");

  // Delete account
  const [showDelete, setShowDelete] = useState(false);
  const [deletePassword, setDeletePassword] = useState("");
  const [deleteConfirmation, setDeleteConfirmation] = useState("");
  const [deleteError, setDeleteError] = useState("");
  const [deleting, setDeleting] = useState(false);

  useEffect(() => {
    // Fetch report settings
    apiJSON("/api/reports/settings").then((data) => {
      setReportEnabled(data.enabled);
      setReportFrequency(data.frequency);
      setExtraEmails((data.extra_emails || []).join(", "));
    }).catch(() => {});

    // Fetch brand profile
    apiJSON<BrandProfile>("/api/brand/profile").then((data) => {
      setProfile(data);
      setProfileCategory(data.category ?? "");
      setProfileMargin(data.gross_margin_pct ?? "");
      setProfileTier(data.primary_market_tier ?? "");
    }).catch(() => {});
  }, []);

  async function saveBrandProfile() {
    try {
      const updated = await apiJSON<BrandProfile>("/api/brand/profile", {
        method: "PUT",
        body: JSON.stringify({
          category: profileCategory === "" ? null : profileCategory,
          gross_margin_pct: profileMargin === "" ? null : profileMargin,
          primary_market_tier: profileTier === "" ? null : profileTier,
        }),
      });
      setProfile(updated);
      setProfileSaved(true);
      setTimeout(() => setProfileSaved(false), 3000);
    } catch {}
  }

  async function saveReportSettings() {
    try {
      await apiJSON("/api/reports/settings", {
        method: "PUT",
        body: JSON.stringify({
          enabled: reportEnabled,
          frequency: reportFrequency,
          extra_emails: extraEmails.split(",").map((e) => e.trim()).filter(Boolean),
        }),
      });
      setReportSaved(true);
      setTimeout(() => setReportSaved(false), 3000);
    } catch {}
  }

  async function generateReportNow() {
    setReportGenerating(true);
    setReportGenerateStatus("");
    try {
      const result = await apiJSON<{ status: string; recipients?: string[] }>(
        "/api/reports/generate-now",
        { method: "POST" },
      );
      if (result.status === "sent") {
        setReportGenerateStatus(`Sent to ${result.recipients?.join(", ") || "your email"}`);
      } else {
        setReportGenerateStatus("Saved — email send may have failed, check your inbox");
      }
    } catch (e: any) {
      // apiJSON throws with message from backend for 4xx/5xx
      setReportGenerateStatus(e?.message || "Failed to generate report");
    } finally {
      setReportGenerating(false);
      setTimeout(() => setReportGenerateStatus(""), 8000);
    }
  }

  async function handleDeleteAccount() {
    setDeleteError("");

    if (deleteConfirmation !== "DELETE MY ACCOUNT") {
      setDeleteError('Type "DELETE MY ACCOUNT" exactly to confirm.');
      return;
    }

    setDeleting(true);
    try {
      await apiJSON("/auth/delete-account", {
        method: "POST",
        body: JSON.stringify({
          password: deletePassword,
          confirmation: deleteConfirmation,
        }),
      });
      clearTokens();
      window.location.href = "/";
    } catch (e: any) {
      setDeleteError(e.message || "Failed to delete account");
    } finally {
      setDeleting(false);
    }
  }

  return (
    <div className="h-full overflow-y-auto bg-slate-100 p-6">
      <div className="max-w-2xl mx-auto space-y-6">
        <h1 className="text-xl font-bold text-slate-900">Settings</h1>

        {/* Plan Info */}
        {plan && (
          <div className="bg-white rounded-2xl border border-slate-200 p-6">
            <h2 className="font-bold text-sm text-slate-900 mb-3">Your Plan</h2>
            <div className="flex items-center justify-between">
              <div>
                <span className="text-lg font-extrabold text-slate-900 capitalize">{plan.plan}</span>
                {plan.plan === "trial" && plan.trial_days_left !== undefined && (
                  <span className="ml-2 text-xs text-amber-600 font-medium">{plan.trial_days_left} days left</span>
                )}
              </div>
              {plan.plan !== "pro" && (
                <a href="mailto:hello@strobdash.com?subject=Upgrade to Pro"
                  className="px-4 py-1.5 bg-amber-400 text-slate-900 rounded-lg text-xs font-bold hover:bg-amber-300 transition-colors">
                  Upgrade
                </a>
              )}
            </div>
            <p className="text-xs text-slate-400 mt-2">
              {plan.chat_enabled ? "Chat + weekly reports" : "Weekly reports only"}
            </p>
          </div>
        )}

        {/* Brand Profile */}
        <div className="bg-white rounded-2xl border border-slate-200 p-6">
          <div className="flex items-center justify-between mb-1">
            <h2 className="font-bold text-sm text-slate-900">Brand Profile</h2>
            {profile && !profile.profile_complete && (
              <span className="text-[10px] font-bold text-amber-700 bg-amber-50 border border-amber-200 rounded px-2 py-0.5 uppercase tracking-wide">
                Incomplete
              </span>
            )}
          </div>
          <p className="text-xs text-slate-500 mb-4">
            We use this to tailor recommendations. A skincare brand in metros gets different
            thresholds than an FMCG brand in Tier-3 — wrong assumptions here = noisy alerts.
          </p>

          <div className="space-y-4">
            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1.5">Category</label>
              <select
                value={profileCategory}
                onChange={(e) => setProfileCategory(e.target.value as BrandCategory | "")}
                className="w-full px-3 py-2 rounded-lg border border-slate-200 bg-slate-50 text-sm focus:outline-none focus:border-amber-500"
              >
                {CATEGORY_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1.5">
                Gross Margin
              </label>
              <select
                value={profileMargin}
                onChange={(e) => {
                  const v = e.target.value;
                  setProfileMargin(v === "" ? "" : Number(v));
                }}
                className="w-full px-3 py-2 rounded-lg border border-slate-200 bg-slate-50 text-sm focus:outline-none focus:border-amber-500"
              >
                {MARGIN_OPTIONS.map((o) => (
                  <option key={String(o.value)} value={o.value}>{o.label}</option>
                ))}
              </select>
              <p className="text-[11px] text-slate-400 mt-1">
                Revenue after COGS. Approximate — you can refine later.
              </p>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1.5">
                Primary Market
              </label>
              <select
                value={profileTier}
                onChange={(e) => setProfileTier(e.target.value as MarketTier | "")}
                className="w-full px-3 py-2 rounded-lg border border-slate-200 bg-slate-50 text-sm focus:outline-none focus:border-amber-500"
              >
                {TIER_OPTIONS.map((o) => (
                  <option key={o.value} value={o.value}>{o.label}</option>
                ))}
              </select>
              <p className="text-[11px] text-slate-400 mt-1">
                Tier 3 markets expect higher COD and RTO — we adjust thresholds accordingly.
              </p>
            </div>

            <button
              onClick={saveBrandProfile}
              className="px-4 py-2 bg-slate-900 text-white text-xs font-semibold rounded-lg hover:bg-slate-800 transition-colors"
            >
              {profileSaved ? "Saved!" : "Save Profile"}
            </button>
          </div>
        </div>

        {/* Report Settings */}
        <div className="bg-white rounded-2xl border border-slate-200 p-6">
          <h2 className="font-bold text-sm text-slate-900 mb-4">Weekly Report Settings</h2>

          <div className="space-y-4">
            <div className="flex items-center justify-between">
              <div>
                <div className="text-sm font-medium text-slate-800">Email reports</div>
                <div className="text-xs text-slate-400">Receive weekly performance reports</div>
              </div>
              <button onClick={() => setReportEnabled(!reportEnabled)}
                className={`w-10 h-6 rounded-full transition-colors ${reportEnabled ? "bg-amber-400" : "bg-slate-200"}`}>
                <div className={`w-4 h-4 rounded-full bg-white shadow-sm transition-transform mx-1 ${reportEnabled ? "translate-x-4" : "translate-x-0"}`} />
              </button>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1.5">Frequency</label>
              <select value={reportFrequency} onChange={(e) => setReportFrequency(e.target.value)}
                className="w-full px-3 py-2 rounded-lg border border-slate-200 bg-slate-50 text-sm focus:outline-none focus:border-amber-500">
                <option value="weekly">Weekly (every Monday)</option>
                <option value="biweekly">Biweekly</option>
                <option value="monthly">Monthly</option>
              </select>
            </div>

            <div>
              <label className="block text-xs font-semibold text-slate-500 uppercase tracking-wider mb-1.5">Additional recipients</label>
              <input type="text" value={extraEmails} onChange={(e) => setExtraEmails(e.target.value)}
                placeholder="cofounder@brand.com, marketer@brand.com"
                className="w-full px-3 py-2 rounded-lg border border-slate-200 bg-slate-50 text-sm focus:outline-none focus:border-amber-500" />
              <p className="text-[11px] text-slate-400 mt-1">Comma-separated. Reports also go to your login email.</p>
            </div>

            <div className="flex items-center gap-2 flex-wrap">
              <button onClick={saveReportSettings}
                className="px-4 py-2 bg-slate-900 text-white text-xs font-semibold rounded-lg hover:bg-slate-800 transition-colors">
                {reportSaved ? "Saved!" : "Save Changes"}
              </button>
              <button
                onClick={generateReportNow}
                disabled={reportGenerating}
                className="px-4 py-2 border-2 border-amber-300 text-amber-700 text-xs font-semibold rounded-lg hover:bg-amber-50 transition-colors disabled:opacity-60 disabled:cursor-not-allowed"
                title="Pull fresh data and email a report now (limited to once per 6 hours)"
              >
                {reportGenerating ? "Generating…" : "Generate report now"}
              </button>
              {reportGenerateStatus && (
                <span className="text-[11px] text-slate-500">{reportGenerateStatus}</span>
              )}
            </div>
          </div>
        </div>

        {/* Danger Zone */}
        <div className="bg-white rounded-2xl border border-red-200 p-6">
          <h2 className="font-bold text-sm text-red-600 mb-2">Danger Zone</h2>
          <p className="text-xs text-slate-500 mb-4">
            Permanently delete your account and all data — integrations, conversations, reports. This cannot be undone.
          </p>

          {!showDelete ? (
            <button onClick={() => setShowDelete(true)}
              className="px-4 py-2 border-2 border-red-200 text-red-600 text-xs font-semibold rounded-lg hover:bg-red-50 transition-colors">
              Delete Account
            </button>
          ) : (
            <div className="space-y-3 bg-red-50 rounded-xl p-4 border border-red-200">
              <p className="text-xs text-red-700 font-medium">
                This will permanently delete:
              </p>
              <ul className="text-xs text-red-600 space-y-1 ml-4 list-disc">
                <li>All connected platform tokens (Shopify, Meta, Google, etc.)</li>
                <li>All chat conversations</li>
                <li>All weekly reports</li>
                <li>All uploaded data (Blinkit, Zepto CSVs)</li>
                <li>Your account</li>
              </ul>

              <div>
                <label className="block text-xs font-semibold text-red-700 mb-1">Your password</label>
                <input type="password" value={deletePassword} onChange={(e) => setDeletePassword(e.target.value)}
                  placeholder="Enter your current password"
                  className="w-full px-3 py-2 rounded-lg border border-red-200 bg-white text-sm focus:outline-none focus:border-red-400" />
              </div>

              <div>
                <label className="block text-xs font-semibold text-red-700 mb-1">
                  Type <span className="font-mono bg-red-100 px-1 rounded">DELETE MY ACCOUNT</span> to confirm
                </label>
                <input type="text" value={deleteConfirmation} onChange={(e) => setDeleteConfirmation(e.target.value)}
                  placeholder="DELETE MY ACCOUNT"
                  className="w-full px-3 py-2 rounded-lg border border-red-200 bg-white text-sm font-mono focus:outline-none focus:border-red-400" />
              </div>

              {deleteError && <p className="text-xs text-red-600 bg-red-100 rounded-lg px-3 py-2">{deleteError}</p>}

              <div className="flex gap-2">
                <button onClick={() => { setShowDelete(false); setDeletePassword(""); setDeleteConfirmation(""); setDeleteError(""); }}
                  className="px-4 py-2 bg-slate-100 text-slate-600 text-xs font-semibold rounded-lg hover:bg-slate-200 transition-colors">
                  Cancel
                </button>
                <button onClick={handleDeleteAccount} disabled={deleting}
                  className="px-4 py-2 bg-red-600 text-white text-xs font-semibold rounded-lg hover:bg-red-700 transition-colors disabled:opacity-50">
                  {deleting ? "Deleting..." : "Permanently Delete Everything"}
                </button>
              </div>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
