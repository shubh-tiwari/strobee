"use client";
import Link from "next/link";
import { useEffect } from "react";
import { useRouter } from "next/navigation";
import { isLoggedIn } from "@/lib/auth";
import StrobeeLogo from "@/components/StrobeeLogo";

export default function LandingPage() {
  const router = useRouter();

  useEffect(() => {
    if (isLoggedIn()) router.push("/chat");
  }, [router]);

  return (
    <div className="min-h-full bg-white">
      {/* Nav */}
      <nav className="flex items-center justify-between px-6 md:px-12 py-4 max-w-6xl mx-auto">
        <div className="flex items-center gap-2.5">
          <StrobeeLogo size="md" />
          <div>
            <span className="font-bold text-lg text-slate-900">Strobdash</span>
            <span className="text-[10px] text-slate-400 ml-1.5 hidden sm:inline">powered by Strobee AI</span>
          </div>
        </div>
        <div className="flex items-center gap-3">
          <Link href="/login" className="text-sm font-semibold text-slate-600 hover:text-slate-900 transition-colors">
            Login
          </Link>
          <Link href="/login?mode=signup" className="text-sm font-semibold text-white bg-slate-900 px-4 py-2 rounded-lg hover:bg-slate-800 transition-colors">
            Start Free
          </Link>
        </div>
      </nav>

      {/* Hero */}
      <section className="px-6 md:px-12 pt-16 pb-20 max-w-6xl mx-auto text-center">
        <div className="inline-flex items-center gap-2 bg-amber-50 border border-amber-200 rounded-full px-4 py-1.5 mb-6">
          <span className="w-2 h-2 rounded-full bg-amber-400 animate-pulse" />
          <span className="text-xs font-semibold text-amber-700">Built for Indian D2C brands</span>
        </div>

        <h1 className="text-4xl md:text-6xl font-extrabold text-slate-900 leading-tight max-w-3xl mx-auto">
          Your Meta ROAS is lying.
          <br />
          <span className="text-transparent bg-clip-text bg-gradient-to-r from-amber-500 to-orange-500">
            See the profit number.
          </span>
        </h1>

        <p className="text-lg md:text-xl text-slate-500 mt-6 max-w-2xl mx-auto leading-relaxed">
          Strobdash connects your Shopify, Meta, Google, and Shiprocket — then shows your
          <strong className="text-slate-700"> contribution ROAS</strong> after RTO, COGS,
          and the losses no ad platform admits. AI chat. Weekly reports. No dashboard to learn.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 mt-10">
          <Link href="/login?mode=signup" className="px-8 py-3.5 bg-slate-900 text-white font-bold rounded-xl hover:bg-slate-800 transition-colors text-sm shadow-lg shadow-slate-300">
            Start 14-Day Free Trial
          </Link>
          <span className="text-xs text-slate-400">No credit card required</span>
        </div>
      </section>

      {/* Worked example — the punch */}
      <section className="bg-slate-50 px-6 md:px-12 py-20">
        <div className="max-w-3xl mx-auto">
          <h2 className="text-center text-2xl md:text-3xl font-bold text-slate-900 mb-3">
            Same campaign. Three different numbers.
          </h2>
          <p className="text-center text-slate-500 mb-10">
            Here&apos;s what actually happens to ₹1 of Meta ad spend on a 35%-margin D2C brand.
          </p>

          <div className="bg-white rounded-2xl border border-slate-200 shadow-sm overflow-hidden">
            <div className="divide-y divide-slate-100">
              <div className="flex items-center justify-between px-6 py-5">
                <div>
                  <div className="text-xs font-semibold text-slate-400 uppercase tracking-wider">Meta Ads dashboard says</div>
                  <div className="text-sm text-slate-600 mt-1">Purchase ROAS (what Meta attributes)</div>
                </div>
                <div className="text-right">
                  <div className="text-3xl font-extrabold text-green-600">2.6</div>
                  <div className="text-[11px] font-semibold text-green-700 uppercase">Looks healthy</div>
                </div>
              </div>
              <div className="flex items-center justify-between px-6 py-5 bg-amber-50/50">
                <div>
                  <div className="text-xs font-semibold text-amber-700 uppercase tracking-wider">After Xpressbees RTO losses</div>
                  <div className="text-sm text-slate-600 mt-1">ROAS after wasted forward + return shipping</div>
                </div>
                <div className="text-right">
                  <div className="text-3xl font-extrabold text-amber-600">1.4</div>
                  <div className="text-[11px] font-semibold text-amber-700 uppercase">Not the healthy part</div>
                </div>
              </div>
              <div className="flex items-center justify-between px-6 py-5 bg-red-50/60">
                <div>
                  <div className="text-xs font-semibold text-red-700 uppercase tracking-wider">At your 35% gross margin</div>
                  <div className="text-sm text-slate-600 mt-1">Contribution ROAS — the actual profit number</div>
                </div>
                <div className="text-right">
                  <div className="text-3xl font-extrabold text-red-600">0.49</div>
                  <div className="text-[11px] font-semibold text-red-700 uppercase">Losing money</div>
                </div>
              </div>
            </div>
            <div className="px-6 py-4 bg-slate-900 text-white text-sm">
              Translation: you&apos;re <strong className="text-amber-400">burning ₹51</strong> on every ₹100 of Meta spend.
              And Meta&apos;s dashboard said you were printing money.
            </div>
          </div>

          <p className="text-center text-xs text-slate-400 mt-6">
            Strobdash pulls the numbers from all four platforms, runs the math, and tells you which campaigns are quietly bleeding — in plain English or Hinglish.
          </p>
        </div>
      </section>

      {/* How it works */}
      <section className="px-6 md:px-12 py-20">
        <div className="max-w-5xl mx-auto">
          <h2 className="text-center text-2xl md:text-3xl font-bold text-slate-900 mb-14">
            Live in 5 minutes
          </h2>

          <div className="grid md:grid-cols-3 gap-8">
            <div className="text-center">
              <div className="w-12 h-12 rounded-full bg-slate-900 text-white font-bold text-lg flex items-center justify-center mx-auto mb-4">1</div>
              <h3 className="font-bold text-slate-900 mb-1">Connect platforms</h3>
              <p className="text-sm text-slate-500">Shopify, Meta, Google, Shiprocket — one click OAuth. Under 2 minutes.</p>
            </div>
            <div className="text-center">
              <div className="w-12 h-12 rounded-full bg-slate-900 text-white font-bold text-lg flex items-center justify-center mx-auto mb-4">2</div>
              <h3 className="font-bold text-slate-900 mb-1">Get your first report</h3>
              <p className="text-sm text-slate-500">See your true ROAS, real CAC, and RTO losses — numbers no other tool shows you.</p>
            </div>
            <div className="text-center">
              <div className="w-12 h-12 rounded-full bg-slate-900 text-white font-bold text-lg flex items-center justify-center mx-auto mb-4">3</div>
              <h3 className="font-bold text-slate-900 mb-1">Ask questions, get answers</h3>
              <p className="text-sm text-slate-500">Chat with Strobee AI like a co-founder. Cross-channel insights, no dashboard required.</p>
            </div>
          </div>
        </div>
      </section>

      {/* Platforms */}
      <section className="bg-slate-50 px-6 md:px-12 py-16">
        <div className="max-w-4xl mx-auto text-center">
          <p className="text-sm font-semibold text-slate-400 uppercase tracking-wider mb-6">Connects with</p>
          <div className="flex flex-wrap items-center justify-center gap-6 md:gap-10">
            {[
              { name: "Shopify", icon: "🛍️" },
              { name: "Meta Ads", icon: "📣" },
              { name: "Google Ads", icon: "🔍" },
              { name: "Amazon", icon: "📦" },
              { name: "Flipkart", icon: "🛒" },
              { name: "Shiprocket", icon: "🚚" },
              { name: "Delhivery", icon: "🚚" },
              { name: "Blinkit", icon: "⚡" },
              { name: "Zepto", icon: "⚡" },
            ].map((p) => (
              <div key={p.name} className="flex items-center gap-1.5 text-slate-500">
                <span className="text-lg">{p.icon}</span>
                <span className="text-sm font-medium">{p.name}</span>
              </div>
            ))}
          </div>
        </div>
      </section>

      {/* Pricing — one plan, one decision */}
      <section className="px-6 md:px-12 py-20" id="pricing">
        <div className="max-w-3xl mx-auto text-center">
          <h2 className="text-2xl md:text-3xl font-bold text-slate-900 mb-3">One plan. No tiering games.</h2>
          <p className="text-slate-500 mb-12">
            Less than your cheapest intern. Smarter than your most expensive analyst.
          </p>

          <div className="bg-slate-900 rounded-2xl p-8 md:p-10 text-left relative overflow-hidden max-w-md mx-auto">
            <div className="absolute top-0 right-0 w-40 h-40 bg-gradient-to-br from-amber-400/20 to-orange-500/20 blur-2xl rounded-full -translate-y-1/2 translate-x-1/2" />
            <div className="relative">
              <div className="flex items-baseline justify-between">
                <div className="text-sm font-semibold text-slate-400 uppercase tracking-wider">Pro</div>
                <div className="text-[10px] font-bold text-amber-400 bg-amber-400/10 border border-amber-400/30 rounded-full px-2.5 py-0.5 uppercase tracking-wide">
                  14-day free trial
                </div>
              </div>
              <div className="mt-3">
                <span className="text-4xl md:text-5xl font-extrabold text-white">₹3,000</span>
                <span className="text-slate-400 text-sm ml-1">/month</span>
              </div>
              <p className="text-sm text-slate-500 mt-2">Your AI growth co-pilot. Everything included.</p>

              <ul className="mt-6 space-y-2.5">
                {[
                  "Contribution ROAS — the honest profit number",
                  "Weekly AI pulse report, every Monday morning",
                  "Unlimited AI chat (English + Hinglish)",
                  "Cross-channel alerts tuned to your category",
                  "All integrations: Shopify, Meta, Google, Shiprocket, Amazon, Flipkart, Blinkit, Zepto",
                  "Priority support",
                ].map((f) => (
                  <li key={f} className="flex items-start gap-2.5 text-sm text-slate-300">
                    <svg width="14" height="14" viewBox="0 0 16 16" className="text-amber-400 shrink-0 mt-0.5">
                      <path d="M13.5 4.5L6 12L2.5 8.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                    <span>{f}</span>
                  </li>
                ))}
              </ul>

              <Link href="/login?mode=signup" className="block mt-8 text-center py-3 bg-amber-400 rounded-xl text-sm font-bold text-slate-900 hover:bg-amber-300 transition-colors">
                Start 14-Day Free Trial
              </Link>
              <p className="text-center text-[11px] text-slate-500 mt-2">
                Full access. No credit card. Cancel anytime.
              </p>
            </div>
          </div>

          <p className="text-sm text-slate-400 mt-8">
            Agency or team with custom needs?{" "}
            <a href="mailto:hello@strobdash.com?subject=Team%20plan%20inquiry" className="text-slate-600 font-semibold hover:text-slate-900 underline decoration-dotted">
              Email us
            </a>{" "}
            — we&apos;ll reply within 24 hours.
          </p>
        </div>
      </section>

      {/* CTA */}
      <section className="bg-slate-900 px-6 md:px-12 py-20 text-center">
        <div className="max-w-2xl mx-auto">
          <StrobeeLogo size="lg" className="mx-auto mb-6" />
          <h2 className="text-2xl md:text-3xl font-bold text-white mb-3">
            Stop guessing. Start knowing.
          </h2>
          <p className="text-slate-400 mb-8">
            14 days full access. No credit card. See your real numbers.
          </p>
          <Link href="/login?mode=signup" className="inline-block px-8 py-3.5 bg-amber-400 text-slate-900 font-bold rounded-xl hover:bg-amber-300 transition-colors text-sm">
            Start Free
          </Link>
        </div>
      </section>

      {/* Footer */}
      <footer className="px-6 md:px-12 py-8 border-t border-slate-100">
        <div className="max-w-6xl mx-auto flex flex-col md:flex-row items-center justify-between gap-4">
          <div className="flex items-center gap-2">
            <StrobeeLogo size="sm" />
            <span className="text-sm font-semibold text-slate-600">Strobdash</span>
          </div>
          <p className="text-xs text-slate-400">
            Powered by Strobee AI. Made for Indian D2C founders.
          </p>
        </div>
      </footer>
    </div>
  );
}
