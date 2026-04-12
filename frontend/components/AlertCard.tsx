import { severityColor } from "@/lib/format";
import type { Alert } from "@/lib/types";

export default function AlertCard({ alert }: { alert: Alert }) {
  const colors = severityColor(alert.severity);

  return (
    <div className={`rounded-xl border p-3.5 ${colors.bg} ${colors.border}`}>
      <div className="flex items-center gap-2 mb-1.5">
        <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold uppercase ${colors.badge}`}>
          {alert.severity}
        </span>
        <span className="text-[10px] text-slate-400 uppercase tracking-wider">{alert.category}</span>
      </div>
      <div className={`text-sm font-semibold ${colors.text} mb-1`}>{alert.title}</div>
      <div className="text-xs text-slate-600 mb-2">{alert.detail}</div>
      <div className="text-xs text-green-700 bg-green-50 rounded-lg px-2.5 py-1.5 border border-green-200">
        → {alert.action}
      </div>
    </div>
  );
}
