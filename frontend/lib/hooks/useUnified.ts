"use client";
import { useState, useEffect, useCallback } from "react";
import { apiJSON } from "../api";
import type { UnifiedResponse } from "../types";

export function useUnified(days: number = 30) {
  const [data, setData] = useState<UnifiedResponse | null>(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetch = useCallback(async () => {
    setLoading(true);
    setError(null);
    try {
      const result = await apiJSON<UnifiedResponse>(
        `/api/unified/?days=${days}`
      );
      setData(result);
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }, [days]);

  useEffect(() => {
    fetch();
  }, [fetch]);

  return { data, loading, error, refetch: fetch };
}
