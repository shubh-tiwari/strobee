"use client";
import { useState, useEffect, useCallback } from "react";
import { apiJSON } from "../api";
import type { PlanInfo } from "../types";

export function usePlan() {
  const [plan, setPlan] = useState<PlanInfo | null>(null);

  const fetch = useCallback(async () => {
    try {
      const data = await apiJSON<PlanInfo>("/api/billing/plan");
      setPlan(data);
    } catch {
      // ignore — billing endpoint may not be available
    }
  }, []);

  useEffect(() => {
    fetch();
  }, [fetch]);

  return { plan, refetch: fetch };
}
