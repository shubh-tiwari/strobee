"use client";
import { useState } from "react";

interface Props {
  label: string;
  value: string;
  sub?: string;
  positive?: boolean;
  tooltip?: string;
}

export default function MetricCard({ label, value, sub, positive, tooltip }: Props) {
  const [showTip, setShowTip] = useState(false);

  return (
    <div className="bg-white rounded-xl border border-slate-200 px-3.5 py-3 min-w-[130px] shrink-0 relative">
      <div className="flex items-center gap-1 mb-1">
        <div className="text-[10px] text-slate-400 font-semibold uppercase tracking-wider">{label}</div>
        {tooltip && (
          <div className="relative"
            onMouseEnter={() => setShowTip(true)}
            onMouseLeave={() => setShowTip(false)}
            onClick={() => setShowTip(!showTip)}>
            <svg width="12" height="12" viewBox="0 0 16 16" className="text-slate-300 hover:text-indigo-400 cursor-help transition-colors">
              <circle cx="8" cy="8" r="7" fill="none" stroke="currentColor" strokeWidth="1.5" />
              <text x="8" y="11.5" textAnchor="middle" fontSize="9" fontWeight="600" fill="currentColor">i</text>
            </svg>
            {showTip && (
              <div className="absolute z-50 bottom-full left-1/2 -translate-x-1/2 mb-1.5 w-52 bg-slate-800 text-white text-[11px] leading-relaxed px-3 py-2 rounded-lg shadow-lg pointer-events-none">
                {tooltip}
                <div className="absolute top-full left-1/2 -translate-x-1/2 w-0 h-0 border-l-4 border-r-4 border-t-4 border-l-transparent border-r-transparent border-t-slate-800" />
              </div>
            )}
          </div>
        )}
      </div>
      <div className="text-lg font-extrabold text-slate-900">{value}</div>
      {sub && (
        <div className={`text-[11px] mt-0.5 font-medium ${positive === true ? "text-green-600" : positive === false ? "text-red-600" : "text-slate-500"}`}>
          {sub}
        </div>
      )}
    </div>
  );
}
