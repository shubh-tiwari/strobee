"use client";
import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useUnified } from "@/lib/hooks/useUnified";
import { formatINR, timeAgo } from "@/lib/format";
import { getStandup, getTasks, type Standup, type Task } from "@/lib/agents";

type Member = { slug: string; icon: string; name: string; createdBy?: string; runnable?: boolean };

const MEMBERS: Member[] = [
  { slug: "attribution", icon: "🎯", name: "Attribution Analyst", createdBy: "attribution_analyst", runnable: true },
  { slug: "media-buyer", icon: "📈", name: "Media Buyer", createdBy: "media_buyer" },
  { slug: "logistics", icon: "🚚", name: "Logistics & RTO", createdBy: "logistics" },
  { slug: "store-cro", icon: "🛒", name: "Store & CRO", createdBy: "store_cro" },
  { slug: "marketplace", icon: "🏬", name: "Marketplace", createdBy: "marketplace" },
  { slug: "qcommerce", icon: "⚡", name: "Q-commerce", createdBy: "qcommerce" },
  { slug: "retention", icon: "💬", name: "Retention", createdBy: "retention" },
  { slug: "brand-strategist", icon: "🎨", name: "Brand Strategist", createdBy: "brand_strategist" },
  { slug: "market-scout", icon: "🔭", name: "Market Scout", runnable: true },
];

function memberStatus(m: Member, tasks: Task[]): { dot: string; label: string; strong: boolean } {
  if (!m.createdBy) return { dot: "bg-line", label: m.runnable ? "on demand" : "—", strong: false };
  const mine = tasks.filter((t) => t.created_by === m.createdBy);
  const crit = mine.filter((t) => t.severity === "critical").length;
  if (crit) return { dot: "bg-red-600", label: `${crit} critical`, strong: true };
  if (mine.length) return { dot: "bg-amber-500", label: `${mine.length} flagged`, strong: true };
  return { dot: "bg-accent", label: "all clear", strong: false };
}

export default function PulsePage() {
  const router = useRouter();
  const { data: unified } = useUnified(30);
  const [standup, setStandup] = useState<Standup | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);
  const [loading, setLoading] = useState(true);
  const [ask, setAsk] = useState("");

  const load = useCallback(async () => {
    try {
      const [s, t] = await Promise.all([getStandup(), getTasks()]);
      setStandup(s);
      setTasks(t);
    } catch { /* non-fatal */ }
    finally { setLoading(false); }
  }, []);
  useEffect(() => { load(); }, [load]);

  const m = unified?.metrics;
  const snap = unified?.snapshot as any;
  const metaReported = snap?.meta?.blended_roas;
  const rto = snap?.logistics?.overall_rto_rate;
  const codRto = snap?.logistics?.cod_rto_rate;
  const growth = snap?.shopify?.order_summary?.revenue_growth_pct;

  const tone = (v: number | null | undefined, warn: number, bad: number, invert = false) => {
    if (v == null) return "text-ink";
    if (invert ? v >= bad : v < bad) return "text-red-700";
    if (invert ? v >= warn : v < warn) return "text-amber-600";
    return "text-accent";
  };

  // Counts only — the actionable cards live on The Desk, not here.
  const needsYou = tasks.filter((t) => !t.assignee && t.status !== "scheduled");
  const inFlight = tasks.filter((t) => t.assignee && t.status !== "scheduled");
  const decisions = needsYou.filter((t) => t.owner === "approval" || t.severity === "critical").length;

  function submitAsk(e: React.FormEvent) {
    e.preventDefault();
    router.push("/chat");
  }

  return (
    <div className="h-full overflow-y-auto bg-canvas">
      <div className="max-w-5xl mx-auto px-4 md:px-6 py-5">

        {/* Top bar */}
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2.5">
            <span className="relative flex h-2.5 w-2.5">
              <span className="animate-ping absolute inline-flex h-full w-full rounded-full bg-accent opacity-50" />
              <span className="relative inline-flex rounded-full h-2.5 w-2.5 bg-accent" />
            </span>
            <div>
              <div className="text-sm font-bold text-ink">{unified ? "Your team is live" : "Waking your team…"}</div>
              <div className="text-[11px] text-muted">
                {standup?.generated_at ? `Updated ${timeAgo(standup.generated_at)}` : "The pulse of your brand"}
              </div>
            </div>
          </div>
          <button onClick={load} className="text-[11px] font-semibold text-muted hover:text-accent">Refresh</button>
        </div>

        {/* Vitals — full width */}
        <div className="grid grid-cols-2 sm:grid-cols-4 gap-2.5">
          <div className="bg-surface border border-line rounded-2xl p-3.5">
            <div className="text-[9.5px] font-bold uppercase tracking-wider text-muted">True ROAS</div>
            <div className={`font-mono font-bold text-2xl mt-1 ${tone(m?.roas_after_rto, 2.5, 2)}`}>{m?.roas_after_rto != null ? `${m.roas_after_rto.toFixed(1)}×` : "—"}</div>
            <div className="text-[10.5px] text-muted mt-0.5">{metaReported != null ? `Meta reports ${metaReported.toFixed(1)}×` : "after RTO"}</div>
          </div>
          <div className="bg-surface border border-line rounded-2xl p-3.5">
            <div className="text-[9.5px] font-bold uppercase tracking-wider text-muted">Contrib ROAS</div>
            <div className={`font-mono font-bold text-2xl mt-1 ${tone(m?.contribution_roas, 2, 1)}`}>{m?.contribution_roas != null ? m.contribution_roas.toFixed(2) : "—"}</div>
            <div className="text-[10.5px] text-muted mt-0.5">after COGS</div>
          </div>
          <div className="bg-surface border border-line rounded-2xl p-3.5">
            <div className="text-[9.5px] font-bold uppercase tracking-wider text-muted">Revenue 30d</div>
            <div className="font-mono font-bold text-2xl mt-1 text-accent">{m ? formatINR(m.total_revenue) : "—"}</div>
            <div className="text-[10.5px] text-muted mt-0.5">{growth != null ? `${growth >= 0 ? "↑" : "↓"} ${Math.abs(growth).toFixed(1)}%` : "channel-distinct"}</div>
          </div>
          <div className="bg-surface border border-line rounded-2xl p-3.5">
            <div className="text-[9.5px] font-bold uppercase tracking-wider text-muted">RTO</div>
            <div className={`font-mono font-bold text-2xl mt-1 ${tone(rto, 15, 25, true)}`}>{rto != null ? `${rto.toFixed(0)}%` : "—"}</div>
            <div className="text-[10.5px] text-muted mt-0.5">{codRto != null ? `COD ${codRto.toFixed(0)}%` : "returns"}</div>
          </div>
        </div>

        {/* Two columns: left = briefing + decisions pointer + Ask · right = team status */}
        <div className="grid md:grid-cols-[1fr_300px] gap-5 mt-5 items-start">

          {/* LEFT — the intelligence */}
          <div className="space-y-3 min-w-0">
            <div className="rounded-2xl border border-line p-4" style={{ background: "linear-gradient(180deg, rgba(62,107,84,0.07), transparent)" }}>
              <div className="text-[10px] font-bold uppercase tracking-wider text-accent">🧭 Chief of Staff · briefing</div>
              {loading ? (
                <div className="text-sm text-muted mt-1.5">Reading your channels…</div>
              ) : standup ? (
                <div className="text-sm text-ink mt-1.5 whitespace-pre-wrap leading-relaxed">{standup.summary}</div>
              ) : (
                <div className="text-sm text-muted mt-1.5">Your team hasn&rsquo;t run yet — the briefing appears here once the standup runs.</div>
              )}
            </div>

            {/* Decisions pointer — the ONLY task reference on Pulse; acting happens on the Desk */}
            <Link
              href="/desk"
              className="block rounded-2xl border border-line bg-surface px-4 py-3.5 hover:border-accent transition-colors group"
            >
              <div className="flex items-center justify-between">
                <div>
                  <div className={`text-sm font-bold ${decisions ? "text-clay" : "text-ink"}`}>
                    {decisions ? `${decisions} decision${decisions > 1 ? "s" : ""} need your call` : needsYou.length ? `${needsYou.length} on your plate` : "Nothing needs you"}
                  </div>
                  <div className="text-[11px] text-muted mt-0.5">
                    {inFlight.length ? `${inFlight.length} in flight with your team · ` : ""}Act &amp; delegate on The Desk
                  </div>
                </div>
                <span className="text-accent text-lg group-hover:translate-x-0.5 transition-transform">→</span>
              </div>
            </Link>

            <form onSubmit={submitAsk} className="bg-surface border border-line rounded-2xl p-3">
              <div className="text-[10px] font-bold uppercase tracking-wider text-muted mb-2">Ask your team a question</div>
              <div className="flex items-center gap-2">
                <input
                  value={ask}
                  onChange={(e) => setAsk(e.target.value)}
                  placeholder="“why is RTO up in Patna?”"
                  className="flex-1 min-w-0 bg-canvas border border-line rounded-lg px-3 py-2 text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent"
                />
                <button type="submit" className="shrink-0 w-9 h-9 rounded-lg bg-accent text-white flex items-center justify-center text-base hover:bg-accent-strong transition-colors" aria-label="Ask">↑</button>
              </div>
            </form>
          </div>

          {/* RIGHT — team status (a roster, not a feed) */}
          <div className="min-w-0">
            <div className="text-[10px] font-bold uppercase tracking-wider text-muted mb-2">Your team</div>
            <div className="rounded-2xl border border-line bg-surface divide-y divide-line overflow-hidden">
              {MEMBERS.map((mem) => {
                const st = memberStatus(mem, tasks);
                return (
                  <Link
                    key={mem.slug}
                    href={`/team/${mem.slug}`}
                    className="flex items-center gap-2.5 px-3 py-2.5 hover:bg-canvas transition-colors"
                  >
                    <span className="relative shrink-0 w-8 h-8 rounded-full bg-canvas border border-line flex items-center justify-center text-sm">
                      {mem.icon}
                      <span className={`absolute -right-0.5 -bottom-0.5 w-2.5 h-2.5 rounded-full border-2 border-surface ${st.dot}`} />
                    </span>
                    <span className="text-[13px] font-medium text-ink truncate flex-1">{mem.name}</span>
                    <span className={`text-[11px] shrink-0 ${st.strong ? "text-clay font-semibold" : "text-muted"}`}>{st.label}</span>
                  </Link>
                );
              })}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}
