import { formatINRFull } from "@/lib/format";
import type { CityProfitability } from "@/lib/types";

export default function CityRow({ city }: { city: CityProfitability }) {
  return (
    <div className="bg-white rounded-xl border border-slate-200 px-4 py-3 flex items-center justify-between">
      <div className="text-sm font-semibold text-slate-900 w-32">{city.city}</div>
      <div className="flex items-center gap-5 text-xs text-slate-600">
        <span>Revenue <span className="font-bold text-slate-900">{formatINRFull(city.revenue)}</span></span>
        <span className={city.rto_rate > 25 ? "text-red-600 font-bold" : ""}>
          RTO {city.rto_rate.toFixed(1)}%
        </span>
        <span>Loss {formatINRFull(city.rto_loss)}</span>
        <span className={`font-bold ${city.net_contribution >= 0 ? "text-green-600" : "text-red-600"}`}>
          Net {formatINRFull(city.net_contribution)}
        </span>
      </div>
    </div>
  );
}
