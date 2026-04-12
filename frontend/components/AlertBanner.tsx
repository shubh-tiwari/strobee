"use client";
import { useState } from "react";
import type { Alert } from "@/lib/types";

interface Props {
  alerts: Alert[];
}

export default function AlertBanner({ alerts }: Props) {
  const [expanded, setExpanded] = useState(false);
  const critical = alerts.filter((a) => a.severity === "critical");
  if (critical.length === 0) return null;

  return (
    <div className="bg-red-50 border-b border-red-200 px-4 py-2">
      <button onClick={() => setExpanded(!expanded)} className="flex items-center gap-2 w-full text-left">
        <span className="text-red-600 text-xs font-bold">🚨 {critical.length} critical alert{critical.length > 1 ? "s" : ""}</span>
        <span className="text-red-400 text-[10px]">{expanded ? "▼" : "▶"}</span>
      </button>
      {expanded && (
        <div className="mt-2 space-y-1">
          {critical.map((a, i) => (
            <div key={i} className="text-xs text-red-700">
              <span className="font-semibold">{a.title}</span> — {a.detail}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
