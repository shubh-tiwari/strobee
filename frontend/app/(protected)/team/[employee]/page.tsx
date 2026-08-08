"use client";
import { useState, useEffect, useCallback } from "react";
import Link from "next/link";
import { useParams } from "next/navigation";
import Markdown from "@/components/Markdown";
import TaskItem from "@/components/TaskItem";
import { getAttribution, getMarketScout, getTasks, type Task } from "@/lib/agents";

type RunResult = { headline: string; body: string; sources?: string[] };
type Employee = {
  icon: string;
  name: string;
  role: string;
  blurb: string;
  mode: "run" | "report" | "orchestrator" | "soon";
  createdBy?: string; // filter standup tasks this employee raised
  cta?: string;
  run?: () => Promise<RunResult>;
};

const EMPLOYEES: Record<string, Employee> = {
  "chief-of-staff": {
    icon: "🧭", name: "Chief of Staff", role: "Runs the team",
    blurb: "Synthesizes every specialist's findings into your daily standup and the decisions that need you.",
    mode: "orchestrator",
  },
  attribution: {
    icon: "🎯", name: "Attribution Analyst", role: "The truth about ROAS",
    blurb: "Reported vs. true ROAS after dedup and RTO, over-attribution, and CAPI health.",
    mode: "run", createdBy: "attribution_analyst", cta: "Run analysis",
    run: async () => { const a = await getAttribution(); return { headline: a.headline, body: a.finding }; },
  },
  "media-buyer": {
    icon: "📈", name: "Media Buyer", role: "Meta + Google spend",
    blurb: "Watches campaign efficiency and proposes budget moves — surfaced as approvals in your standup.",
    mode: "report", createdBy: "media_buyer",
  },
  logistics: {
    icon: "🚚", name: "Logistics & RTO", role: "Delivery + returns",
    blurb: "Watches courier performance, RTO rate, and COD-vs-prepaid losses.",
    mode: "report", createdBy: "logistics",
  },
  "market-scout": {
    icon: "🔭", name: "Market Scout", role: "The outside world",
    blurb: "What competitors are running and which formats are trending — live web research.",
    mode: "run", cta: "Scout the market",
    run: async () => { const s = await getMarketScout(); return { headline: s.headline, body: s.intel, sources: s.sources }; },
  },
  "store-cro": {
    icon: "🛒", name: "Store & CRO", role: "Shopify storefront",
    blurb: "Returns, out-of-stock vs. advertised, AOV, and revenue trend on your store.",
    mode: "report", createdBy: "store_cro",
  },
  marketplace: {
    icon: "🏬", name: "Marketplace", role: "Amazon + Flipkart",
    blurb: "Listings out of stock while ads still run, ACoS, and buy-box health.",
    mode: "report", createdBy: "marketplace",
  },
  qcommerce: {
    icon: "⚡", name: "Q-commerce", role: "Blinkit + Zepto",
    blurb: "Dark-store availability, fill rate, and ad efficiency.",
    mode: "report", createdBy: "qcommerce",
  },
  retention: {
    icon: "💬", name: "Retention", role: "Repeat + LTV",
    blurb: "Repeat rate, win-back, and lifetime value — profit without ad spend.",
    mode: "report", createdBy: "retention",
  },
  "brand-strategist": {
    icon: "🎨", name: "Brand Strategist", role: "Positioning + creative",
    blurb: "The message across channels, the brand-vs-performance balance, and returns as an expectation gap.",
    mode: "report", createdBy: "brand_strategist",
  },
};

export default function EmployeePage() {
  const params = useParams<{ employee: string }>();
  const emp = EMPLOYEES[params.employee];

  const [result, setResult] = useState<RunResult | null>(null);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [tasks, setTasks] = useState<Task[]>([]);

  const createdBy = emp?.createdBy;
  const loadTasks = useCallback(async () => {
    if (!createdBy) return;
    try {
      const all = await getTasks();
      setTasks(all.filter((t) => t.created_by === createdBy));
    } catch { /* non-fatal */ }
  }, [createdBy]);

  useEffect(() => { loadTasks(); }, [loadTasks]);

  if (!emp) {
    return (
      <div className="flex items-center justify-center h-full text-muted">
        Unknown employee.
        <Link href="/team" className="ml-1.5 text-accent underline">Back to team</Link>
      </div>
    );
  }

  async function run() {
    if (!emp.run) return;
    setBusy(true); setErr(null);
    try { setResult(await emp.run()); }
    catch (e: unknown) { setErr(e instanceof Error ? e.message : "Failed"); }
    finally { setBusy(false); }
  }

  return (
    <div className="h-full overflow-y-auto bg-canvas">
      <div className="bg-surface border-b border-line px-6 py-5">
        <Link href="/team" className="text-xs text-muted hover:text-accent">← Team</Link>
        <div className="mt-2 flex items-center gap-3">
          <div className="text-2xl">{emp.icon}</div>
          <div>
            <h1 className="text-lg font-bold text-ink">{emp.name}</h1>
            <p className="text-xs text-muted">{emp.role}</p>
          </div>
        </div>
        <p className="text-sm text-muted mt-3 max-w-[54ch]">{emp.blurb}</p>
      </div>

      <div className="max-w-3xl mx-auto px-4 md:px-6 py-6 space-y-5">
        {emp.mode === "orchestrator" && (
          <Link href="/standup" className="block bg-surface rounded-card border border-line p-5 hover:border-accent/40 transition-colors">
            <div className="text-sm font-semibold text-ink">Open the standup →</div>
            <p className="text-xs text-muted mt-1">The full briefing and the decisions across the whole team.</p>
          </Link>
        )}

        {emp.mode === "soon" && (
          <div className="bg-surface/60 rounded-card border border-dashed border-line p-5 text-sm text-muted">
            Joining the team soon.
          </div>
        )}

        {emp.mode === "run" && (
          <section className="bg-surface rounded-card border border-line p-5">
            <div className="flex items-center justify-between mb-2">
              <div className="text-[10px] font-bold uppercase tracking-wider text-muted">On demand</div>
              <button
                disabled={busy}
                onClick={run}
                className="text-xs font-semibold px-3.5 py-2 rounded-lg bg-accent text-white hover:bg-accent-strong disabled:opacity-50 transition-colors"
              >
                {busy ? "Working…" : emp.cta}
              </button>
            </div>
            {err && <div className="text-[11px] text-red-700 mb-2">{err}</div>}
            {result ? (
              <>
                <div className="text-sm font-semibold text-ink mb-1">{result.headline}</div>
                <Markdown content={result.body} />
                {result.sources && result.sources.length > 0 && (
                  <div className="mt-2 text-[11px] text-muted">
                    Sources:{" "}
                    {result.sources.slice(0, 3).map((u, i) => (
                      <a key={i} href={u} target="_blank" rel="noreferrer" className="underline mr-2 hover:text-accent">{i + 1}</a>
                    ))}
                  </div>
                )}
              </>
            ) : (
              <div className="text-xs text-muted">Run to see this employee&rsquo;s latest read.</div>
            )}
          </section>
        )}

        {createdBy && (
          <section>
            <div className="text-[10px] font-bold uppercase tracking-wider text-muted mb-2">
              Open items from {emp.name}
            </div>
            {tasks.length === 0 ? (
              <div className="text-sm text-muted bg-surface rounded-card border border-line p-5">
                Nothing open from {emp.name} right now.
              </div>
            ) : (
              <div className="space-y-3">
                {tasks.map((t) => <TaskItem key={t.id} task={t} onChange={loadTasks} />)}
              </div>
            )}
          </section>
        )}

        <div className="flex gap-4 text-xs text-muted pt-1">
          <Link href="/chat" className="hover:text-accent font-medium">Ask your team →</Link>
          <Link href="/dashboard" className="hover:text-accent font-medium">Open the data room →</Link>
        </div>
      </div>
    </div>
  );
}
