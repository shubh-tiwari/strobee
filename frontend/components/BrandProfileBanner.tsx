"use client";
import { useState, useEffect } from "react";
import Link from "next/link";
import { useBrandProfile } from "@/lib/hooks/useBrandProfile";

// Re-surface the nudge after 7 days even if dismissed — if the profile's still
// incomplete, the user is missing out on tailored thresholds every day.
const SNOOZE_DAYS = 7;
const STORAGE_KEY = "brand-profile-banner-dismissed-at";

export default function BrandProfileBanner() {
  const { profile } = useBrandProfile();
  const [dismissed, setDismissed] = useState(true); // default hidden until we check

  useEffect(() => {
    const raw = typeof window !== "undefined" ? localStorage.getItem(STORAGE_KEY) : null;
    if (!raw) {
      setDismissed(false);
      return;
    }
    const ts = parseInt(raw, 10);
    if (isNaN(ts)) {
      setDismissed(false);
      return;
    }
    const daysSince = (Date.now() - ts) / (1000 * 60 * 60 * 24);
    setDismissed(daysSince < SNOOZE_DAYS);
  }, []);

  function dismiss() {
    localStorage.setItem(STORAGE_KEY, String(Date.now()));
    setDismissed(true);
  }

  if (!profile || profile.profile_complete || dismissed) return null;

  return (
    <div className="bg-amber-50 border-b border-amber-200 px-6 py-3 flex items-center gap-3">
      <div className="flex-1">
        <p className="text-xs text-amber-900">
          <strong>Complete your brand profile</strong> — we&apos;ll tune thresholds for your
          category, margin, and market tier. Without it, alerts use generic defaults and
          may flag normal numbers as issues.
        </p>
      </div>
      <Link
        href="/settings"
        className="px-3 py-1.5 bg-amber-400 text-slate-900 text-xs font-semibold rounded-lg hover:bg-amber-300 transition-colors whitespace-nowrap"
      >
        Complete profile
      </Link>
      <button
        onClick={dismiss}
        className="text-amber-700 hover:text-amber-900 text-sm leading-none"
        aria-label="Dismiss"
        title="Remind me in a week"
      >
        ×
      </button>
    </div>
  );
}
