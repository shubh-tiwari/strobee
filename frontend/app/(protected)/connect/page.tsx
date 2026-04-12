"use client";
import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { apiJSON } from "@/lib/api";
import { PLATFORMS } from "@/lib/constants";
import PlatformCard from "@/components/PlatformCard";
import type { IntegrationsResponse, Integration } from "@/lib/types";

export default function ConnectPage() {
  const [data, setData] = useState<IntegrationsResponse | null>(null);
  const [loading, setLoading] = useState(true);

  const fetchIntegrations = useCallback(async () => {
    try {
      const resp = await apiJSON<IntegrationsResponse>("/api/integrations/");
      setData(resp);
    } catch {
      // ignore
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchIntegrations();
  }, [fetchIntegrations]);

  const connectedMap: Record<string, Integration> = {};
  data?.connected.forEach((c) => {
    connectedMap[c.platform] = c;
  });

  const allPlatforms = Object.keys(PLATFORMS);
  const connectedCount = data?.connected.length || 0;

  return (
    <div className="h-full overflow-y-auto bg-slate-100 p-6">
      <div className="max-w-4xl mx-auto">
        <div className="mb-6">
          <h1 className="text-xl font-bold text-slate-900">Connect Your Platforms</h1>
          <p className="text-sm text-slate-500 mt-1">
            The more you connect, the smarter your AI co-founder gets. Cross-channel insights only work when channels are connected.
          </p>
          {connectedCount > 0 && (
            <div className="mt-3 flex items-center gap-2">
              <div className="h-1.5 flex-1 max-w-xs bg-slate-200 rounded-full overflow-hidden">
                <div
                  className="h-full bg-gradient-to-r from-indigo-500 to-violet-500 rounded-full transition-all duration-500"
                  style={{ width: `${Math.min(100, (connectedCount / allPlatforms.length) * 100)}%` }}
                />
              </div>
              <span className="text-xs text-slate-500 font-medium">
                {connectedCount}/{allPlatforms.length} connected
              </span>
            </div>
          )}
        </div>

        {loading ? (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {[1, 2, 3, 4, 5, 6].map((i) => (
              <div key={i} className="bg-white rounded-xl border border-slate-200 p-4 animate-pulse">
                <div className="flex items-center gap-2.5 mb-3">
                  <div className="w-8 h-8 bg-slate-100 rounded-lg" />
                  <div>
                    <div className="w-20 h-3 bg-slate-100 rounded mb-1" />
                    <div className="w-12 h-2 bg-slate-100 rounded" />
                  </div>
                </div>
                <div className="w-full h-8 bg-slate-100 rounded-lg" />
              </div>
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {allPlatforms.map((platform) => (
              <PlatformCard
                key={platform}
                platform={platform}
                connected={connectedMap[platform]}
                onUpdate={fetchIntegrations}
              />
            ))}
          </div>
        )}

        <div className="mt-8 text-center">
          <Link href="/chat"
            className="inline-flex items-center gap-2 px-6 py-2.5 bg-indigo-500 text-white font-semibold rounded-lg hover:bg-indigo-600 text-sm transition-colors shadow-md shadow-indigo-200">
            Continue to Chat →
          </Link>
          <p className="text-xs text-slate-400 mt-2">You can always come back to connect more platforms</p>
        </div>
      </div>
    </div>
  );
}
