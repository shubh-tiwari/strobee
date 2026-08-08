"use client";
import { useState } from "react";
import Link from "next/link";
import { severityColor } from "@/lib/format";
import {
  type Task,
  setTaskStatus,
  approveTask,
  rejectTask,
  assignTask,
} from "@/lib/agents";

// Map a task's author back to its employee page (alert_engine has no page).
const AUTHOR: Record<string, { slug: string; name: string }> = {
  attribution_analyst: { slug: "attribution", name: "Attribution Analyst" },
  media_buyer: { slug: "media-buyer", name: "Media Buyer" },
  logistics: { slug: "logistics", name: "Logistics & RTO" },
  market_scout: { slug: "market-scout", name: "Market Scout" },
  chief_of_staff: { slug: "chief-of-staff", name: "Chief of Staff" },
  store_cro: { slug: "store-cro", name: "Store & CRO" },
  marketplace: { slug: "marketplace", name: "Marketplace" },
  qcommerce: { slug: "qcommerce", name: "Q-commerce" },
  retention: { slug: "retention", name: "Retention" },
  brand_strategist: { slug: "brand-strategist", name: "Brand Strategist" },
};

export default function TaskItem({
  task,
  onChange,
  compact = false,
  assignable,
}: {
  task: Task;
  onChange: () => void;
  compact?: boolean;
  // When provided (The Desk), show an inline "delegate to employee" picker.
  assignable?: { key: string; name: string }[];
}) {
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const colors = severityColor(task.severity || "info");
  const isApproval = task.owner === "approval" && task.status === "waiting_approval";
  const author = AUTHOR[task.created_by];

  async function act(fn: () => Promise<unknown>) {
    setBusy(true);
    setErr(null);
    try {
      await fn();
      onChange();
    } catch (e: unknown) {
      setErr(e instanceof Error ? e.message : "Something went wrong");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className={`rounded-card border ${compact ? "p-3" : "p-4"} ${colors.bg} ${colors.border}`}>
      <div className="flex items-center gap-2 mb-1.5 flex-wrap">
        {task.severity && (
          <span className={`px-1.5 py-0.5 rounded text-[10px] font-bold uppercase ${colors.badge}`}>
            {task.severity}
          </span>
        )}
        {isApproval && (
          <span className="px-1.5 py-0.5 rounded text-[10px] font-bold uppercase bg-clay/15 text-clay">
            🔐 approval
          </span>
        )}
        <span className="text-[10px] text-muted uppercase tracking-wider">
          {task.created_by.replace(/_/g, " ")}
        </span>
        {task.assignee && (
          <span className="px-1.5 py-0.5 rounded text-[10px] font-bold uppercase bg-accent/12 text-accent">
            → {task.assignee.replace(/_/g, " ")}
          </span>
        )}
      </div>

      <div className={`text-sm font-semibold ${colors.text} mb-1`}>{task.title}</div>
      {task.detail && (
        <div className={`text-xs text-muted mb-2 ${compact ? "line-clamp-2" : "whitespace-pre-wrap"}`}>
          {task.detail}
        </div>
      )}

      <div className="flex items-center gap-2 flex-wrap">
        {isApproval ? (
          <>
            <button
              disabled={busy}
              onClick={() => act(() => approveTask(task.id))}
              className="text-xs font-semibold px-3.5 py-1.5 rounded-lg bg-clay text-white hover:bg-clay-strong disabled:opacity-50 transition-colors"
            >
              Approve
            </button>
            <button
              disabled={busy}
              onClick={() => act(() => rejectTask(task.id))}
              className="text-xs font-semibold px-3.5 py-1.5 rounded-lg bg-surface border border-line text-muted hover:bg-canvas disabled:opacity-50 transition-colors"
            >
              Reject
            </button>
          </>
        ) : (
          <>
            <button
              disabled={busy}
              onClick={() => act(() => setTaskStatus(task.id, "done"))}
              className="text-xs font-semibold px-3.5 py-1.5 rounded-lg bg-accent text-white hover:bg-accent-strong disabled:opacity-50 transition-colors"
            >
              Done
            </button>
            <button
              disabled={busy}
              onClick={() => act(() => setTaskStatus(task.id, "dismissed"))}
              className="text-xs font-semibold px-3.5 py-1.5 rounded-lg bg-surface border border-line text-muted hover:bg-canvas disabled:opacity-50 transition-colors"
            >
              Dismiss
            </button>
          </>
        )}

        {assignable && !isApproval && (
          <select
            disabled={busy}
            value={task.assignee || ""}
            onChange={(e) => act(() => assignTask(task.id, e.target.value || null))}
            title="Delegate to an employee"
            aria-label="Delegate to an employee"
            className="ml-auto text-xs bg-surface border border-line rounded-lg px-2 py-1.5 text-muted focus:outline-none focus:border-accent disabled:opacity-50"
          >
            <option value="">Delegate…</option>
            {assignable.map((a) => (
              <option key={a.key} value={a.key}>{a.name}</option>
            ))}
          </select>
        )}
      </div>

      {!compact && (
        <div className="mt-2 text-[10px] text-muted">
          {isApproval
            ? "Approve — let the team act (within your cap) · Reject — decline"
            : "Done — mark handled · Dismiss — stop showing this"}
        </div>
      )}

      {author && (
        <Link href={`/team/${author.slug}`} className="inline-block mt-2 text-[11px] text-muted hover:text-accent">
          from {author.name} →
        </Link>
      )}

      {err && <div className="text-[11px] text-red-700 mt-2">{err}</div>}
    </div>
  );
}
