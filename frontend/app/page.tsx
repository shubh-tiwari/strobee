"use client";
import Link from "next/link";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { isLoggedIn } from "@/lib/auth";
import StrobeeLogo from "@/components/StrobeeLogo";

const PULSE = "0,20 90,20 108,20 120,6 132,34 144,20 175,20 190,20 202,3 214,37 226,20 300,20";

const TEAM = [
  { icon: "🎯", name: "Attribution Analyst", line: "Your true ROAS after dedup + RTO — not the inflated dashboard number." },
  { icon: "📈", name: "Media Buyer", line: "Watches Meta + Google, proposes budget moves you approve with one tap." },
  { icon: "🚚", name: "Logistics & RTO", line: "Which courier is quietly eating your margin, and where." },
  { icon: "🔭", name: "Market Scout", line: "What your competitors are running, and what's trending — right now." },
  { icon: "🎨", name: "Brand Strategist", line: "The message that actually converts, by category." },
  { icon: "🧭", name: "Chief of Staff", line: "Pulls it together into one morning standup and the decisions that need you." },
];

export default function LandingPage() {
  const router = useRouter();
  useEffect(() => {
    if (isLoggedIn()) router.push("/pulse");
  }, [router]);

  return (
    <div className="min-h-full bg-canvas text-ink">
      {/* Nav */}
      <nav className="flex items-center justify-between px-6 md:px-12 py-4 max-w-6xl mx-auto">
        <div className="flex items-center gap-2.5">
          <StrobeeLogo size="md" />
          <div>
            <span className="font-bold text-lg text-ink">Strobee</span>
            <span className="text-[10px] text-muted ml-1.5 hidden sm:inline">an AI growth team</span>
          </div>
        </div>
        <div className="flex items-center gap-4">
          <Link href="/scout" className="text-sm font-semibold text-muted hover:text-ink transition-colors hidden sm:inline">
            Free scout
          </Link>
          <Link href="/login" className="text-sm font-semibold text-muted hover:text-ink transition-colors">Login</Link>
          <Link href="/login?mode=signup" className="text-sm font-semibold text-white bg-accent px-4 py-2 rounded-lg hover:bg-accent-strong transition-colors">
            Start free
          </Link>
        </div>
      </nav>

      {/* Hero — the thesis: the gap between reported and true */}
      <section className="px-6 md:px-12 pt-14 pb-16 max-w-4xl mx-auto text-center">
        <div className="inline-flex items-center gap-2 bg-accent/10 border border-accent/20 rounded-full px-4 py-1.5 mb-7">
          <span className="w-2 h-2 rounded-full bg-accent animate-pulse" />
          <span className="text-xs font-semibold text-accent">Built for Indian D2C founders</span>
        </div>

        <h1 className="text-4xl md:text-6xl font-extrabold tracking-tight leading-[1.02] max-w-3xl mx-auto">
          Your Meta says <span className="text-accent">2.6×</span>.
          <br />
          Your team says the truth is <span className="text-accent">1.4×</span>.
        </h1>

        <svg className="pulse-line w-56 h-6 mx-auto mt-6" viewBox="0 0 300 40" preserveAspectRatio="none" aria-hidden="true">
          <polyline points={PULSE} />
        </svg>

        <p className="text-lg md:text-xl text-muted mt-6 max-w-2xl mx-auto leading-relaxed">
          Strobee is an <strong className="text-ink">AI growth team</strong> — six specialists that read Shopify,
          Meta, Google and Shiprocket together, brief you every morning, and move budget only with your OK.
          Plain English or Hinglish.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 mt-9">
          <Link href="/login?mode=signup" className="px-8 py-3.5 bg-accent text-white font-bold rounded-xl hover:bg-accent-strong transition-colors text-sm">
            Start 14-day free trial
          </Link>
          <Link href="/scout" className="px-6 py-3.5 text-sm font-semibold text-ink border border-line rounded-xl hover:border-accent/40 transition-colors">
            See your competitors&rsquo; ads — free →
          </Link>
        </div>
        <p className="text-xs text-muted mt-3">No credit card required.</p>
      </section>

      {/* Worked example — the punch */}
      <section className="bg-surface border-y border-line px-6 md:px-12 py-20">
        <div className="max-w-3xl mx-auto">
          <h2 className="text-center text-2xl md:text-3xl font-bold mb-3">Your ad dashboards are lying to you.</h2>
          <p className="text-center text-muted mb-10">Same campaign, three very different numbers — here&rsquo;s ₹1 of Meta spend on a 35%-margin D2C brand.</p>

          <div className="bg-canvas rounded-card border border-line overflow-hidden">
            <div className="divide-y divide-line">
              <div className="flex items-center justify-between px-6 py-5">
                <div>
                  <div className="text-xs font-semibold text-muted uppercase tracking-wider">Meta Ads dashboard</div>
                  <div className="text-sm text-muted mt-1">Purchase ROAS (gross, pre-shipping)</div>
                </div>
                <div className="text-right">
                  <div className="text-3xl font-extrabold text-green-700">2.6×</div>
                  <div className="text-[11px] font-semibold text-green-700 uppercase">Looks healthy</div>
                </div>
              </div>
              <div className="flex items-center justify-between px-6 py-5">
                <div>
                  <div className="text-xs font-semibold text-amber-700 uppercase tracking-wider">After courier RTO losses</div>
                  <div className="text-sm text-muted mt-1">ROAS after forward + return shipping</div>
                </div>
                <div className="text-right">
                  <div className="text-3xl font-extrabold text-amber-600">1.4×</div>
                  <div className="text-[11px] font-semibold text-amber-700 uppercase">Math shifts</div>
                </div>
              </div>
              <div className="flex items-center justify-between px-6 py-5">
                <div>
                  <div className="text-xs font-semibold text-red-700 uppercase tracking-wider">At 35% gross margin</div>
                  <div className="text-sm text-muted mt-1">Contribution ROAS — the profit number</div>
                </div>
                <div className="text-right">
                  <div className="text-3xl font-extrabold text-red-700">0.49×</div>
                  <div className="text-[11px] font-semibold text-red-700 uppercase">Losing money</div>
                </div>
              </div>
            </div>
            <div className="px-6 py-4 bg-ink text-canvas text-sm">
              You&rsquo;re <strong className="text-accent" style={{ color: "#8fbf9f" }}>burning ₹51 of profit</strong> on every ₹100 of Meta spend.
              The dashboard number wasn&rsquo;t wrong — just incomplete.
            </div>
          </div>
        </div>
      </section>

      {/* Meet your team — the platform framing */}
      <section className="px-6 md:px-12 py-20">
        <div className="max-w-5xl mx-auto">
          <h2 className="text-center text-2xl md:text-3xl font-bold mb-2">You don&rsquo;t get a dashboard. You get a team.</h2>
          <p className="text-center text-muted mb-12 max-w-2xl mx-auto">
            Six AI specialists watch your channels around the clock. Every morning, one standup — what they found, and the calls that need you.
          </p>
          <div className="grid sm:grid-cols-2 lg:grid-cols-3 gap-4">
            {TEAM.map((m) => (
              <div key={m.name} className="bg-surface rounded-card border border-line p-5">
                <div className="text-2xl mb-2">{m.icon}</div>
                <div className="font-bold text-sm">{m.name}</div>
                <p className="text-xs text-muted mt-1 leading-relaxed">{m.line}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* How it works */}
      <section className="bg-surface border-y border-line px-6 md:px-12 py-20">
        <div className="max-w-5xl mx-auto">
          <h2 className="text-center text-2xl md:text-3xl font-bold mb-14">Live in 5 minutes</h2>
          <div className="grid md:grid-cols-3 gap-8">
            {[
              { n: 1, t: "Connect your channels", d: "Shopify, Meta, Google, Shiprocket — one-click OAuth. Under two minutes." },
              { n: 2, t: "Your team reads everything", d: "They reconcile the channels, find the leaks, and draft the fixes overnight." },
              { n: 3, t: "Approve, and they act", d: "A morning standup plus decisions. Nothing touches your ad spend without your tap." },
            ].map((s) => (
              <div key={s.n} className="text-center">
                <div className="w-12 h-12 rounded-full bg-accent text-white font-bold text-lg flex items-center justify-center mx-auto mb-4">{s.n}</div>
                <h3 className="font-bold mb-1">{s.t}</h3>
                <p className="text-sm text-muted">{s.d}</p>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing */}
      <section className="px-6 md:px-12 py-20" id="pricing">
        <div className="max-w-3xl mx-auto text-center">
          <h2 className="text-2xl md:text-3xl font-bold mb-3">The growth co-founder you can&rsquo;t afford — for ₹3,000/month.</h2>
          <p className="text-muted mb-12">One plan, no tiering games. Less than your cheapest intern, sharper than your most expensive analyst.</p>

          <div className="bg-ink text-canvas rounded-[calc(var(--radius-card)+6px)] p-8 md:p-10 text-left max-w-md mx-auto">
            <div className="flex items-baseline justify-between">
              <div className="text-sm font-semibold text-canvas/60 uppercase tracking-wider">Pro</div>
              <div className="text-[10px] font-bold text-accent bg-accent/15 border border-accent/30 rounded-full px-2.5 py-0.5 uppercase tracking-wide">
                14-day free trial
              </div>
            </div>
            <div className="mt-3">
              <span className="text-4xl md:text-5xl font-extrabold">₹3,000</span>
              <span className="text-canvas/50 text-sm ml-1">/month</span>
            </div>
            <p className="text-sm text-canvas/60 mt-2">Your whole AI growth team. Everything included.</p>
            <ul className="mt-6 space-y-2.5">
              {[
                "Daily standup + the decisions that need you",
                "True + contribution ROAS after RTO and COGS",
                "Approve-to-act budget moves (with a spend cap)",
                "Market Scout: competitor ads + trends",
                "Every integration — Shopify, Meta, Google, Shiprocket, Amazon, Flipkart, Blinkit, Zepto",
                "Chat with your team in English or Hinglish",
              ].map((f) => (
                <li key={f} className="flex items-start gap-2.5 text-sm text-canvas/80">
                  <svg width="14" height="14" viewBox="0 0 16 16" className="text-accent shrink-0 mt-0.5" style={{ color: "#8fbf9f" }}>
                    <path d="M13.5 4.5L6 12L2.5 8.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                  </svg>
                  <span>{f}</span>
                </li>
              ))}
            </ul>
            <Link href="/login?mode=signup" className="block mt-8 text-center py-3 bg-accent rounded-xl text-sm font-bold text-white hover:bg-accent-strong transition-colors">
              Start 14-day free trial
            </Link>
            <p className="text-center text-[11px] text-canvas/50 mt-2">Full access. No credit card. Cancel anytime.</p>
          </div>
        </div>
      </section>

      {/* Scout lead magnet */}
      <section className="px-6 md:px-12 pb-4">
        <div className="max-w-3xl mx-auto bg-accent/10 border border-accent/20 rounded-card px-6 py-6 flex flex-col sm:flex-row items-center justify-between gap-4 text-center sm:text-left">
          <div>
            <div className="font-bold text-ink">Curious what your competitors are running?</div>
            <p className="text-sm text-muted">Get a free competitor + trend scout for your category. No login.</p>
          </div>
          <Link href="/scout" className="shrink-0 px-5 py-2.5 bg-accent text-white font-bold rounded-lg text-sm hover:bg-accent-strong transition-colors">
            Run the free scout →
          </Link>
        </div>
      </section>

      {/* Final CTA */}
      <section className="px-6 md:px-12 py-20 text-center">
        <StrobeeLogo size="lg" className="mx-auto mb-6" />
        <h2 className="text-2xl md:text-3xl font-bold mb-3">Stop guessing. Start knowing.</h2>
        <p className="text-muted mb-8">14 days full access. No credit card. See your real numbers.</p>
        <Link href="/login?mode=signup" className="inline-block px-8 py-3.5 bg-accent text-white font-bold rounded-xl hover:bg-accent-strong transition-colors text-sm">
          Start free
        </Link>
      </section>

      {/* Footer */}
      <footer className="px-6 md:px-12 py-8 border-t border-line">
        <div className="max-w-6xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <StrobeeLogo size="sm" />
            <span className="text-sm font-semibold text-muted">Strobee · by Strobedash</span>
          </div>
          <p className="text-xs text-muted">The Pulse of Your Brand. Made for Indian D2C founders.</p>
        </div>
      </footer>
    </div>
  );
}
