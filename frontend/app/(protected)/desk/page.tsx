"use client";
import { useState, useEffect, useCallback, useRef } from "react";
import TaskItem from "@/components/TaskItem";
import { useSSE } from "@/lib/hooks/useSSE";
import { getTasks, setTaskStatus, assignTask, type Task } from "@/lib/agents";
import { timeAgo } from "@/lib/format";
import type { TaskAction } from "@/lib/types";

// employee key → chip. Keys match the task engine's assignee / created_by.
const EMP: Record<string, { icon: string; name: string }> = {
  attribution_analyst: { icon: "🎯", name: "Attribution" },
  media_buyer: { icon: "📈", name: "Media Buyer" },
  logistics: { icon: "🚚", name: "Logistics" },
  store_cro: { icon: "🛒", name: "Store & CRO" },
  marketplace: { icon: "🏬", name: "Marketplace" },
  qcommerce: { icon: "⚡", name: "Q-commerce" },
  retention: { icon: "💬", name: "Retention" },
  brand_strategist: { icon: "🎨", name: "Brand" },
  market_scout: { icon: "🔭", name: "Market Scout" },
};
const emp = (k: string | null) => (k && EMP[k]) || { icon: "🧭", name: k || "team" };

const SEV: Record<string, number> = { critical: 0, warning: 1, info: 2 };
const byStakes = (a: Task, b: Task) =>
  (SEV[a.severity || "info"] ?? 2) - (SEV[b.severity || "info"] ?? 2) ||
  b.updated_at.localeCompare(a.updated_at);

const isToday = (iso: string | null) =>
  !!iso && new Date(iso).toDateString() === new Date().toDateString();

function GroupLabel({ icon, text, count, tone }: { icon: string; text: string; count: number; tone: string }) {
  return (
    <div className="flex items-center gap-2 mb-2.5 mt-6">
      <span className="text-sm">{icon}</span>
      <h2 className={`text-[11px] font-bold uppercase tracking-[0.12em] ${tone}`}>{text}</h2>
      <span className="text-[11px] text-muted">{count}</span>
      <span className="flex-1 h-px bg-line ml-1" />
    </div>
  );
}

export default function DeskPage() {
  const { send } = useSSE();
  const convRef = useRef<string | null>(null);

  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [cmd, setCmd] = useState("");
  const [sending, setSending] = useState(false);
  const [reply, setReply] = useState("");
  const [busyId, setBusyId] = useState<string | null>(null);

  const load = useCallback(async () => {
    try { setTasks(await getTasks(true)); }
    catch { /* non-fatal */ }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const runCommand = useCallback((text: string) => {
    if (!text.trim() || sending) return;
    setSending(true);
    setReply("");
    let acc = "";
    const acted: TaskAction[] = [];
    send(text.trim(), 30, convRef.current, {
      onConversationId: (id) => { convRef.current = id; },
      onText: (chunk) => { acc += chunk; setReply(acc); },
      onTaskAction: (a) => { acted.push(a); },
      onDone: () => {
        setSending(false);
        setCmd("");
        if (acted.length) load();
        if (!acc.trim()) setReply(acted.length ? "Done — updated your Desk." : "Nothing to change.");
      },
      onError: (msg) => {
        setSending(false);
        setReply(msg.includes("limit") ? msg : "Couldn’t reach your team. Is the AI key configured?");
      },
    });
  }, [send, sending, load]);

  async function quick(id: string, fn: () => Promise<unknown>) {
    setBusyId(id);
    try { await fn(); await load(); } finally { setBusyId(null); }
  }

  const open = tasks.filter((t) => !["done", "dismissed"].includes(t.status));
  const needsYou = open.filter((t) => !t.assignee && t.status !== "scheduled").sort(byStakes);
  const inFlight = open.filter((t) => t.assignee && t.status !== "scheduled").sort(byStakes);
  const scheduled = open.filter((t) => t.status === "scheduled").sort(byStakes);
  const doneToday = tasks.filter((t) => t.status === "done" && isToday(t.resolved_at)).slice(0, 6);

  const decisions = needsYou.filter((t) => t.owner === "approval" || t.severity === "critical").length;
  const lead = decisions
    ? `${decisions} decision${decisions > 1 ? "s" : ""} need your call`
    : needsYou.length + inFlight.length > 0
    ? `${needsYou.length} on your plate · ${inFlight.length} with your team`
    : "All clear — tell your team what’s next";

  return (
    <div className="h-full overflow-y-auto bg-canvas">
      <div className="max-w-2xl mx-auto px-4 md:px-6 py-6">

        {/* Command bar — the hero. Say it, the team acts. */}
        <form
          onSubmit={(e) => { e.preventDefault(); runCommand(cmd); }}
          className="rounded-2xl border border-line bg-surface p-1.5 shadow-sm focus-within:border-accent focus-within:ring-2 focus-within:ring-accent/15 transition-all"
        >
          <div className="flex items-center gap-2">
            <span className="pl-2.5 text-lg select-none" aria-hidden>🎙</span>
            <input
              value={cmd}
              onChange={(e) => setCmd(e.target.value)}
              disabled={sending}
              placeholder="Tell your team what to do…  “have the media buyer pause anything under 1× ROAS”"
              className="flex-1 min-w-0 bg-transparent py-2.5 text-sm text-ink placeholder:text-muted/80 focus:outline-none disabled:opacity-60"
            />
            <button
              type="submit"
              disabled={!cmd.trim() || sending}
              className="shrink-0 w-9 h-9 rounded-xl bg-accent text-white flex items-center justify-center text-base hover:bg-accent-strong disabled:opacity-40 transition-colors"
              aria-label="Send command"
            >
              {sending ? <span className="inline-block w-3.5 h-3.5 border-2 border-white/40 border-t-white rounded-full animate-spin" /> : "↑"}
            </button>
          </div>
        </form>

        {/* Lead line + agent reply */}
        <div className="mt-2.5 px-1">
          <p className={`text-sm ${decisions ? "text-clay font-semibold" : "text-muted"}`}>{lead}</p>
          {reply && <p className="text-xs text-ink mt-1.5 whitespace-pre-wrap bg-accent/5 border border-accent/20 rounded-xl px-3 py-2">{reply}</p>}
        </div>

        {loading ? (
          <div className="text-sm text-muted mt-8">Loading your desk…</div>
        ) : (
          <>
            {/* NEEDS YOU */}
            <GroupLabel icon="⚡" text="Needs you" count={needsYou.length} tone="text-clay" />
            {needsYou.length === 0 ? (
              <p className="text-xs text-muted bg-surface border border-line rounded-2xl px-4 py-3">Nothing needs you right now.</p>
            ) : (
              <div className="space-y-2.5">
                {needsYou.map((t) => <TaskItem key={t.id} task={t} onChange={load} compact assignable={Object.entries(EMP).map(([key, v]) => ({ key, name: `${v.icon} ${v.name}` }))} />)}
              </div>
            )}

            {/* IN FLIGHT */}
            <GroupLabel icon="🔄" text="In flight · with your team" count={inFlight.length} tone="text-accent" />
            {inFlight.length === 0 ? (
              <p className="text-xs text-muted bg-surface border border-line rounded-2xl px-4 py-3">Nothing delegated. Ask above to hand work to an employee.</p>
            ) : (
              <div className="space-y-2">
                {inFlight.map((t) => {
                  const e = emp(t.assignee);
                  return (
                    <div key={t.id} className="flex items-center gap-3 rounded-2xl border border-line bg-surface px-3.5 py-3">
                      <span className="relative shrink-0 w-9 h-9 rounded-full bg-accent/10 flex items-center justify-center text-base">
                        {e.icon}
                        <span className="absolute -right-0.5 -bottom-0.5 w-2.5 h-2.5 rounded-full bg-accent border-2 border-surface animate-pulse" />
                      </span>
                      <div className="min-w-0 flex-1">
                        <div className="text-sm font-medium text-ink truncate">{t.title}</div>
                        <div className="text-[11px] text-muted">{e.name} · working</div>
                      </div>
                      <button disabled={busyId === t.id} onClick={() => quick(t.id, () => assignTask(t.id, null))} className="text-[11px] font-semibold text-muted hover:text-ink disabled:opacity-40">↩ recall</button>
                      <button disabled={busyId === t.id} onClick={() => quick(t.id, () => setTaskStatus(t.id, "done"))} className="text-[11px] font-semibold text-accent hover:text-accent-strong disabled:opacity-40">✓ done</button>
                    </div>
                  );
                })}
              </div>
            )}

            {/* SCHEDULED */}
            <GroupLabel icon="🗓" text="Scheduled" count={scheduled.length} tone="text-muted" />
            {scheduled.length === 0 ? (
              <p className="text-xs text-muted bg-surface border border-line rounded-2xl px-4 py-3">No recurring work yet — try “every Monday, sweep marketplace reimbursements”.</p>
            ) : (
              <div className="space-y-2">
                {scheduled.map((t) => {
                  const sched = t.schedule;
                  const e = emp(t.assignee);
                  return (
                    <div key={t.id} className="flex items-center gap-3 rounded-2xl border border-line border-dashed bg-surface px-3.5 py-3">
                      <span className="shrink-0 text-base">🗓</span>
                      <div className="min-w-0 flex-1">
                        <div className="text-sm font-medium text-ink truncate">{t.title}</div>
                        <div className="text-[11px] text-muted">{t.assignee ? `${e.icon} ${e.name} · ` : ""}{sched || "scheduled"}</div>
                      </div>
                      <button disabled={busyId === t.id} onClick={() => quick(t.id, () => setTaskStatus(t.id, "dismissed"))} className="text-[11px] font-semibold text-muted hover:text-clay disabled:opacity-40">cancel</button>
                    </div>
                  );
                })}
              </div>
            )}
            {scheduled.length > 0 && (
              <p className="text-[10.5px] text-muted mt-2 px-1">Scheduled runs are recorded — automatic firing lands soon.</p>
            )}

            {/* DONE TODAY — peak-end wins */}
            {doneToday.length > 0 && (
              <>
                <GroupLabel icon="✓" text="Done today" count={doneToday.length} tone="text-accent" />
                <div className="space-y-1.5">
                  {doneToday.map((t) => (
                    <div key={t.id} className="flex items-center gap-2.5 px-1.5 py-1">
                      <span className="text-accent text-sm">✓</span>
                      <span className="text-sm text-muted line-through decoration-line truncate flex-1">{t.title}</span>
                      <span className="text-[10.5px] text-muted shrink-0">{timeAgo(t.resolved_at || t.updated_at)}</span>
                    </div>
                  ))}
                </div>
              </>
            )}
          </>
        )}
      </div>
    </div>
  );
}
