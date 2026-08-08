"use client";
import Link from "next/link";

const CARDS = [
  {
    href: "/connect",
    icon: "🔌",
    title: "Connect your data",
    blurb: "Wire up Shopify, Meta, Google, Shiprocket and more so your team has something to read.",
  },
  {
    href: "/settings",
    icon: "⚙️",
    title: "Brand & account settings",
    blurb: "Category, margin, market tier, report preferences — the context that sharpens your team's judgement.",
  },
];

export default function SetupPage() {
  return (
    <div className="h-full overflow-y-auto bg-canvas">
      <div className="bg-surface border-b border-line px-6 py-5">
        <h1 className="text-lg font-bold text-ink">Setup</h1>
        <p className="text-xs text-muted">The back office — hire the team and wire the data.</p>
      </div>

      <div className="max-w-3xl mx-auto px-4 md:px-6 py-6 grid sm:grid-cols-2 gap-4">
        {CARDS.map((c) => (
          <Link
            key={c.href}
            href={c.href}
            className="bg-surface rounded-card border border-line p-5 hover:border-accent/40 transition-colors"
          >
            <div className="text-2xl mb-2">{c.icon}</div>
            <div className="text-sm font-semibold text-ink">{c.title}</div>
            <p className="text-xs text-muted mt-1">{c.blurb}</p>
            <div className="mt-3 text-xs font-semibold text-accent">Open →</div>
          </Link>
        ))}
      </div>
    </div>
  );
}
