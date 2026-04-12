"use client";
import { useState } from "react";
import { PLATFORMS } from "@/lib/constants";
import { apiJSON } from "@/lib/api";
import ConfirmDialog from "./ConfirmDialog";
import type { ConnectResponse, Integration } from "@/lib/types";

interface Props {
  platform: string;
  connected?: Integration;
  onUpdate: () => void;
}

export default function PlatformCard({ platform, connected, onUpdate }: Props) {
  const meta = PLATFORMS[platform] || { name: platform, color: "#6366f1", icon: "🔌", type: "api_key" };
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [fields, setFields] = useState<Record<string, string>>({});
  const [confirmDisconnect, setConfirmDisconnect] = useState(false);

  const isConnected = connected && connected.status === "connected";

  async function handleConnect() {
    setLoading(true);
    setError("");
    try {
      const body: Record<string, any> = {};

      if (meta.type === "oauth") {
        if (platform === "shopify") body.shop_domain = fields.shop_domain;
      } else if (meta.type === "api_key") {
        body.api_key = fields.api_key;
      } else if (meta.type === "credentials") {
        Object.assign(body, fields);
      }

      const resp = await apiJSON<ConnectResponse>(`/api/integrations/${platform}/connect`, {
        method: "POST",
        body: JSON.stringify(body),
      });

      if (resp.type === "oauth" && resp.auth_url) {
        window.open(resp.auth_url, "_blank", "width=600,height=700");
      }

      onUpdate();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  async function handleDisconnect() {
    setConfirmDisconnect(false);
    setLoading(true);
    try {
      await apiJSON(`/api/integrations/${platform}`, { method: "DELETE" });
      onUpdate();
    } catch (e: any) {
      setError(e.message);
    } finally {
      setLoading(false);
    }
  }

  function updateField(key: string, value: string) {
    setFields((prev) => ({ ...prev, [key]: value }));
  }

  return (
    <>
      <div className={`bg-white rounded-xl border p-4 ${isConnected ? "border-green-200" : "border-slate-200"}`}>
        <div className="flex items-center justify-between mb-3">
          <div className="flex items-center gap-2.5">
            <span className="text-xl">{meta.icon}</span>
            <div>
              <div className="font-semibold text-sm text-slate-900">{meta.name}</div>
              <div className="text-[10px] text-slate-400 uppercase tracking-wider">{meta.type.replace("_", " ")}</div>
            </div>
          </div>
          {isConnected && (
            <span className="px-2 py-0.5 rounded-full text-[10px] font-semibold bg-green-100 text-green-700">Connected</span>
          )}
        </div>

        {isConnected ? (
          <div className="space-y-2">
            {connected!.shop_domain && <p className="text-xs text-slate-500">{connected!.shop_domain}</p>}
            {connected!.account_id && <p className="text-xs text-slate-500">ID: {connected!.account_id}</p>}
            <button onClick={() => setConfirmDisconnect(true)} disabled={loading}
              className="w-full py-1.5 text-xs font-semibold text-slate-500 border border-slate-200 rounded-lg hover:bg-red-50 hover:text-red-600 hover:border-red-200 disabled:opacity-50 transition-colors">
              {loading ? "..." : "Disconnect"}
            </button>
          </div>
        ) : (
          <div className="space-y-2">
            {/* OAuth: Shopify needs shop domain */}
            {meta.type === "oauth" && platform === "shopify" && (
              <input type="text" placeholder="mybrand.myshopify.com" value={fields.shop_domain || ""}
                onChange={(e) => updateField("shop_domain", e.target.value)}
                className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 bg-slate-50 focus:outline-none focus:border-indigo-500" />
            )}

            {/* API key platforms */}
            {meta.type === "api_key" && (
              <input type="text" placeholder="API Key / Token" value={fields.api_key || ""}
                onChange={(e) => updateField("api_key", e.target.value)}
                className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 bg-slate-50 focus:outline-none focus:border-indigo-500" />
            )}

            {/* Credential platforms */}
            {meta.type === "credentials" && platform === "shiprocket" && (
              <>
                <input type="text" placeholder="Email" value={fields.email || ""} onChange={(e) => updateField("email", e.target.value)}
                  className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 bg-slate-50 focus:outline-none focus:border-indigo-500" />
                <input type="password" placeholder="Password" value={fields.password || ""} onChange={(e) => updateField("password", e.target.value)}
                  className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 bg-slate-50 focus:outline-none focus:border-indigo-500" />
              </>
            )}
            {meta.type === "credentials" && platform === "amazon" && (
              <>
                <input type="text" placeholder="Refresh Token" value={fields.refresh_token || ""} onChange={(e) => updateField("refresh_token", e.target.value)}
                  className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 bg-slate-50 focus:outline-none focus:border-indigo-500" />
                <input type="text" placeholder="Seller ID" value={fields.seller_id || ""} onChange={(e) => updateField("seller_id", e.target.value)}
                  className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 bg-slate-50 focus:outline-none focus:border-indigo-500" />
              </>
            )}
            {meta.type === "credentials" && platform === "flipkart" && (
              <>
                <input type="text" placeholder="Client ID" value={fields.client_id || ""} onChange={(e) => updateField("client_id", e.target.value)}
                  className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 bg-slate-50 focus:outline-none focus:border-indigo-500" />
                <input type="text" placeholder="Client Secret" value={fields.client_secret || ""} onChange={(e) => updateField("client_secret", e.target.value)}
                  className="w-full px-2.5 py-1.5 text-xs rounded-lg border border-slate-200 bg-slate-50 focus:outline-none focus:border-indigo-500" />
              </>
            )}

            {/* CSV platforms */}
            {meta.type === "csv_upload" && (
              <p className="text-[11px] text-slate-400">Upload CSV after connecting</p>
            )}

            {error && <p className="text-[11px] text-red-500">{error}</p>}

            <button onClick={handleConnect} disabled={loading}
              className="w-full py-1.5 text-xs font-semibold text-white bg-indigo-500 rounded-lg hover:bg-indigo-600 disabled:opacity-50">
              {loading ? "..." : meta.type === "oauth" ? "Connect via OAuth" : meta.type === "csv_upload" ? "Enable" : "Connect"}
            </button>
          </div>
        )}
      </div>

      <ConfirmDialog
        open={confirmDisconnect}
        title={`Disconnect ${meta.name}?`}
        message={`This will remove the ${meta.name} integration. You'll stop receiving data from this platform until you reconnect.`}
        confirmLabel="Disconnect"
        danger
        onConfirm={handleDisconnect}
        onCancel={() => setConfirmDisconnect(false)}
      />
    </>
  );
}
