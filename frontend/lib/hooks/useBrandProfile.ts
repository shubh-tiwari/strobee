"use client";
import { useState, useEffect, useCallback } from "react";
import { apiJSON } from "../api";
import type { BrandProfile } from "../types";

/**
 * Fetches the current brand's profile once per mount. Used by:
 *   - BrandProfileBanner (dashboard) — drives the "complete your profile" nudge
 *   - Settings page — drives the profile form
 */
export function useBrandProfile() {
  const [profile, setProfile] = useState<BrandProfile | null>(null);
  const [loading, setLoading] = useState(true);

  const refetch = useCallback(async () => {
    setLoading(true);
    try {
      const data = await apiJSON<BrandProfile>("/api/brand/profile");
      setProfile(data);
    } catch {
      // swallow — endpoint may briefly 401 during token refresh
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    refetch();
  }, [refetch]);

  return { profile, loading, refetch };
}
