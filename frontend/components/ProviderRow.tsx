import { formatINRFull } from "@/lib/format";
import type { ProviderScore } from "@/lib/types";

export default function ProviderRow({ provider }: { provider: ProviderScore }) {
  const recColor = provider.recommendation === "keep" ? "text-green-700 bg-green-50" :
    provider.recommendation === "reduce" ? "text-amber-700 bg-amber-50" : "text-red-700 bg-red-50";

  return (
    <div className="bg-white rounded-xl border border-slate-200 px-4 py-3 flex items-center justify-between">
      <div className="flex items-center gap-3">
        <div className="text-sm font-semibold text-slate-900 capitalize w-24">{provider.provider}</div>
        <div className="text-xs text-slate-500">
          Score <span className="font-bold text-slate-900">{provider.score}</span>/100
        </div>
      </div>
      <div className="flex items-center gap-4 text-xs text-slate-600">
        <span>Del {provider.delivery_rate.toFixed(1)}%</span>
        <span>RTO {provider.rto_rate.toFixed(1)}%</span>
        <span>{provider.avg_delivery_days.toFixed(1)}d</span>
        <span>{formatINRFull(provider.avg_cost)}/ship</span>
        <span className={`px-2 py-0.5 rounded-md font-bold text-[10px] uppercase ${recColor}`}>
          {provider.recommendation}
        </span>
      </div>
    </div>
  );
}
