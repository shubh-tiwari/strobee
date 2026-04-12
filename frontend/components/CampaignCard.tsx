import { formatINRFull, roasColor } from "@/lib/format";

interface Props {
  name: string;
  spend: number;
  revenue?: number;
  roas: number;
  ctr?: number;
  cpm?: number;
  purchases?: number;
  creative?: string;
}

export default function CampaignCard({ name, spend, revenue, roas, ctr, cpm, purchases, creative }: Props) {
  return (
    <div className={`bg-white rounded-xl border p-3.5 ${roas < 2 ? "border-red-200" : "border-slate-200"}`}>
      <div className="flex items-start justify-between mb-2.5">
        <div>
          <div className="text-[13px] font-bold text-slate-900">{name}</div>
          {creative && <div className="text-[11px] text-slate-400">{creative}</div>}
        </div>
        <div className={`px-2 py-0.5 rounded-md text-xs font-extrabold ${roasColor(roas)}`}>
          ROAS {roas.toFixed(2)}
        </div>
      </div>
      <div className="flex gap-4 text-xs">
        <div><span className="text-slate-400">Spend </span><span className="font-bold text-slate-900">{formatINRFull(spend)}</span></div>
        {revenue != null && <div><span className="text-slate-400">Revenue </span><span className="font-bold text-slate-900">{formatINRFull(revenue)}</span></div>}
        {purchases != null && <div><span className="text-slate-400">Purchases </span><span className="font-bold text-slate-900">{purchases}</span></div>}
      </div>
      {roas < 2 && (
        <div className="mt-2 bg-red-50 rounded-md px-2.5 py-1.5 text-[11px] text-red-600 font-semibold">
          ROAS below 2.0 — consider pausing or refreshing creative
        </div>
      )}
    </div>
  );
}
