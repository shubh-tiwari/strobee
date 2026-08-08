"use client";
import { useState } from "react";
import Link from "next/link";
import StrobeeLogo from "@/components/StrobeeLogo";
import Markdown from "@/components/Markdown";
import { getAPIBase } from "@/lib/api";

const PULSE = "0,20 90,20 108,20 120,6 132,34 144,20 175,20 190,20 202,3 214,37 226,20 300,20";

const CATEGORIES = [
  "skincare", "beauty", "fashion", "fmcg", "food", "beverages",
  "wellness", "supplements", "electronics", "home", "jewellery", "other",
];

interface ScoutPreview {
  headline: string;
  preview: string;
  sources: string[];
  available: boolean;
  cta: string;
}

export default function ScoutPage() {
  const [email, setEmail] = useState("");
  const [category, setCategory] = useState("skincare");
  const [brand, setBrand] = useState("");
  const [competitors, setCompetitors] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [result, setResult] = useState<ScoutPreview | null>(null);

  async function submit(e: React.FormEvent) {
    e.preventDefault();
    setBusy(true);
    setError(null);
    setResult(null);
    try {
      const resp = await fetch(`${getAPIBase()}/api/scout/preview`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          email: email.trim(),
          category,
          brand_name: brand.trim() || undefined,
          competitors: competitors
            ? competitors.split(",").map((s) => s.trim()).filter(Boolean)
            : undefined,
        }),
      });
      if (!resp.ok) {
        const err = await resp.json().catch(() => ({ detail: resp.statusText }));
        throw new Error(err.detail || resp.statusText);
      }
      setResult(await resp.json());
    } catch (e: unknown) {
      setError(e instanceof Error ? e.message : "Something went wrong. Try again.");
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="min-h-full bg-canvas text-ink">
      <nav className="flex items-center justify-between px-6 md:px-12 py-4 max-w-4xl mx-auto">
        <Link href="/" className="flex items-center gap-2.5">
          <StrobeeLogo size="md" />
          <span className="font-bold text-lg text-ink">Strobee</span>
        </Link>
        <Link href="/login?mode=signup" className="text-sm font-semibold text-white bg-accent px-4 py-2 rounded-lg hover:bg-accent-strong transition-colors">
          Start free
        </Link>
      </nav>

      <div className="max-w-2xl mx-auto px-6 md:px-12 py-10">
        <div className="text-center">
          <div className="inline-flex items-center gap-2 bg-accent/10 border border-accent/20 rounded-full px-4 py-1.5 mb-6">
            <span className="w-2 h-2 rounded-full bg-accent animate-pulse" />
            <span className="text-xs font-semibold text-accent">Free · no login</span>
          </div>
          <h1 className="text-3xl md:text-4xl font-extrabold tracking-tight leading-tight">
            See what your competitors are running.
          </h1>
          <svg className="pulse-line w-44 h-5 mx-auto mt-5" viewBox="0 0 300 40" preserveAspectRatio="none" aria-hidden="true">
            <polyline points={PULSE} />
          </svg>
          <p className="text-muted mt-5 max-w-md mx-auto">
            Strobee&rsquo;s Market Scout researches current competitor ad angles and trending
            formats in your category — with sources. Here&rsquo;s a free taste.
          </p>
        </div>

        <form onSubmit={submit} className="mt-8 bg-surface rounded-card border border-line p-5 md:p-6 space-y-4">
          <div>
            <label className="block text-xs font-semibold text-muted uppercase tracking-wider mb-1.5">Work email</label>
            <input
              type="email" required value={email} onChange={(e) => setEmail(e.target.value)}
              placeholder="founder@brand.com"
              className="w-full px-3 py-2.5 rounded-lg border border-line bg-canvas text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent"
            />
          </div>
          <div className="grid sm:grid-cols-2 gap-4">
            <div>
              <label className="block text-xs font-semibold text-muted uppercase tracking-wider mb-1.5">Category</label>
              <select
                value={category} onChange={(e) => setCategory(e.target.value)}
                className="w-full px-3 py-2.5 rounded-lg border border-line bg-canvas text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent capitalize"
              >
                {CATEGORIES.map((c) => <option key={c} value={c} className="capitalize">{c}</option>)}
              </select>
            </div>
            <div>
              <label className="block text-xs font-semibold text-muted uppercase tracking-wider mb-1.5">Your brand <span className="text-muted/70 normal-case">(optional)</span></label>
              <input
                type="text" value={brand} onChange={(e) => setBrand(e.target.value)}
                placeholder="e.g. Aura Skincare"
                className="w-full px-3 py-2.5 rounded-lg border border-line bg-canvas text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent"
              />
            </div>
          </div>
          <div>
            <label className="block text-xs font-semibold text-muted uppercase tracking-wider mb-1.5">Competitors to focus on <span className="text-muted/70 normal-case">(optional, comma-separated)</span></label>
            <input
              type="text" value={competitors} onChange={(e) => setCompetitors(e.target.value)}
              placeholder="e.g. Minimalist, The Derma Co"
              className="w-full px-3 py-2.5 rounded-lg border border-line bg-canvas text-sm focus:outline-none focus:border-accent focus:ring-1 focus:ring-accent"
            />
          </div>

          {error && <p className="text-sm text-red-700 bg-red-50 border border-red-200 rounded-lg px-3 py-2">{error}</p>}

          <button
            type="submit" disabled={busy}
            className="w-full py-3 bg-accent text-white font-bold rounded-xl hover:bg-accent-strong transition-colors disabled:opacity-50 text-sm"
          >
            {busy ? "Scouting the market…" : "Run my free scout"}
          </button>
          <p className="text-center text-[11px] text-muted">Takes ~20 seconds. We&rsquo;ll email you the full report.</p>
        </form>

        {result && (
          <div className="mt-6 bg-surface rounded-card border border-line p-5 md:p-6">
            <div className="text-[10px] font-bold uppercase tracking-wider text-accent mb-2">🔭 Market Scout</div>
            <div className="text-base font-semibold text-ink mb-2">{result.headline}</div>
            {result.preview && <Markdown content={result.preview} />}
            {result.sources.length > 0 && (
              <div className="mt-3 text-[11px] text-muted">
                Sources:{" "}
                {result.sources.slice(0, 3).map((u, i) => (
                  <a key={i} href={u} target="_blank" rel="noreferrer" className="underline mr-2 hover:text-accent">{i + 1}</a>
                ))}
              </div>
            )}
            <div className="mt-5 pt-5 border-t border-line flex flex-col sm:flex-row items-center justify-between gap-3">
              <p className="text-sm text-muted">{result.cta}</p>
              <Link href="/login?mode=signup" className="shrink-0 px-5 py-2.5 bg-accent text-white font-bold rounded-lg text-sm hover:bg-accent-strong transition-colors">
                Start free trial →
              </Link>
            </div>
          </div>
        )}

        <p className="text-center text-xs text-muted mt-8">
          <Link href="/" className="hover:text-ink transition-colors">← Back to home</Link>
        </p>
      </div>
    </div>
  );
}
