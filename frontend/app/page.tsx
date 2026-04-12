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
            We show the real numbers.
          </span>
        </h1>

        <p className="text-lg md:text-xl text-slate-500 mt-6 max-w-2xl mx-auto leading-relaxed">
          Strobdash connects your Shopify, Meta Ads, Google Ads, and Shiprocket — then tells you your
          <strong className="text-slate-700"> true ROAS after RTO losses</strong>.
          Weekly reports. AI chat. Zero dashboards to learn.
        </p>

        <div className="flex flex-col sm:flex-row items-center justify-center gap-3 mt-10">
          <Link href="/login?mode=signup" className="px-8 py-3.5 bg-slate-900 text-white font-bold rounded-xl hover:bg-slate-800 transition-colors text-sm shadow-lg shadow-slate-300">
            Start 14-Day Free Trial
          </Link>
          <span className="text-xs text-slate-400">No credit card required</span>
        </div>
      </section>

      {/* Problem → Solution */}
      <section className="bg-slate-50 px-6 md:px-12 py-20">
        <div className="max-w-5xl mx-auto">
          <h2 className="text-center text-2xl md:text-3xl font-bold text-slate-900 mb-12">
            Every tool shows you data in silos. <br className="hidden md:block" />
            <span className="text-slate-400">We connect the dots.</span>
          </h2>

          <div className="grid md:grid-cols-3 gap-6">
            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
              <div className="w-10 h-10 rounded-lg bg-red-50 flex items-center justify-center text-lg mb-4">
                🎯
              </div>
              <h3 className="font-bold text-slate-900 mb-2">True ROAS</h3>
              <p className="text-sm text-slate-500 leading-relaxed">
                Meta says your ROAS is 2.6. After Xpressbees RTO losses, it&apos;s actually 1.4.
                We factor in shipping losses that no ad platform shows you.
              </p>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
              <div className="w-10 h-10 rounded-lg bg-amber-50 flex items-center justify-center text-lg mb-4">
                📊
              </div>
              <h3 className="font-bold text-slate-900 mb-2">Monday Morning Report</h3>
              <p className="text-sm text-slate-500 leading-relaxed">
                Every Monday, your inbox gets a pulse check — what&apos;s broken, what&apos;s working,
                and exactly what to fix this week. In plain English or Hinglish.
              </p>
            </div>

            <div className="bg-white rounded-2xl border border-slate-200 p-6 shadow-sm">
              <div className="w-10 h-10 rounded-lg bg-indigo-50 flex items-center justify-center text-lg mb-4">
                💬
              </div>
              <h3 className="font-bold text-slate-900 mb-2">Ask Anything</h3>
              <p className="text-sm text-slate-500 leading-relaxed">
                &quot;Mera COD return rate zyada hai — kya karun?&quot; Ask in Hindi, English, or Hinglish.
                Get specific, actionable advice with real numbers.
              </p>
            </div>
          </div>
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

      {/* Pricing */}
      <section className="px-6 md:px-12 py-20" id="pricing">
        <div className="max-w-5xl mx-auto text-center">
          <h2 className="text-2xl md:text-3xl font-bold text-slate-900 mb-3">Simple pricing</h2>
          <p className="text-slate-500 mb-12">Less than your cheapest intern. Smarter than your most expensive analyst.</p>

          <div className="grid md:grid-cols-3 gap-5 max-w-4xl mx-auto">
            {/* Starter */}
            <div className="bg-white rounded-2xl border-2 border-amber-300 p-7 text-left relative">
              <div className="absolute -top-3 left-1/2 -translate-x-1/2 bg-amber-400 text-slate-900 text-[10px] font-bold px-3 py-0.5 rounded-full uppercase">Most Popular</div>
              <div className="text-sm font-semibold text-amber-600 uppercase tracking-wider">Starter</div>
              <div className="mt-2">
                <span className="text-3xl font-extrabold text-slate-900">₹1,000</span>
                <span className="text-slate-400 text-sm">/month</span>
              </div>
              <p className="text-xs text-slate-400 mt-1">Weekly pulse on autopilot</p>
              <ul className="mt-5 space-y-2.5">
                {["Weekly AI-powered reports", "Cross-channel true ROAS", "Smart alerts + actions", "All platform integrations", "Report history"].map((f) => (
                  <li key={f} className="flex items-center gap-2 text-sm text-slate-600">
                    <svg width="14" height="14" viewBox="0 0 16 16" className="text-green-500 shrink-0">
                      <path d="M13.5 4.5L6 12L2.5 8.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                    {f}
                  </li>
                ))}
              </ul>
              <Link href="/login?mode=signup" className="block mt-7 text-center py-2.5 bg-amber-400 rounded-xl text-sm font-bold text-slate-900 hover:bg-amber-300 transition-colors">
                Start 14-Day Free Trial
              </Link>
              <p className="text-center text-[11px] text-slate-400 mt-2">No credit card required</p>
            </div>

            {/* Pro */}
            <div className="bg-slate-900 rounded-2xl p-7 text-left">
              <div className="text-sm font-semibold text-slate-400 uppercase tracking-wider">Pro</div>
              <div className="mt-2">
                <span className="text-3xl font-extrabold text-white">₹3,000</span>
                <span className="text-slate-400 text-sm">/month</span>
              </div>
              <p className="text-xs text-slate-500 mt-1">Your AI growth co-pilot</p>
              <ul className="mt-5 space-y-2.5">
                {["Everything in Starter", "Unlimited AI chat", "English + Hinglish support", "Deep-dive analysis (Sonnet)", "Priority support"].map((f) => (
                  <li key={f} className="flex items-center gap-2 text-sm text-slate-300">
                    <svg width="14" height="14" viewBox="0 0 16 16" className="text-amber-400 shrink-0">
                      <path d="M13.5 4.5L6 12L2.5 8.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                    {f}
                  </li>
                ))}
              </ul>
              <Link href="/login?mode=signup" className="block mt-7 text-center py-2.5 bg-white rounded-xl text-sm font-bold text-slate-900 hover:bg-slate-100 transition-colors">
                Start 14-Day Free Trial
              </Link>
              <p className="text-center text-[11px] text-slate-500 mt-2">No credit card required</p>
            </div>

            {/* Enterprise */}
            <div className="bg-white rounded-2xl border border-slate-200 p-7 text-left">
              <div className="text-sm font-semibold text-slate-400 uppercase tracking-wider">Enterprise</div>
              <div className="mt-2">
                <span className="text-3xl font-extrabold text-slate-900">Custom</span>
              </div>
              <p className="text-xs text-slate-400 mt-1">For growth teams &amp; agencies</p>
              <ul className="mt-5 space-y-2.5">
                {["Everything in Pro", "Multiple team seats", "Custom report templates", "Competitor tracking", "Dedicated Slack channel", "Quarterly strategy call"].map((f) => (
                  <li key={f} className="flex items-center gap-2 text-sm text-slate-600">
                    <svg width="14" height="14" viewBox="0 0 16 16" className="text-green-500 shrink-0">
                      <path d="M13.5 4.5L6 12L2.5 8.5" fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round" />
                    </svg>
                    {f}
                  </li>
                ))}
              </ul>
              <a href="mailto:hello@strobdash.com?subject=Enterprise Plan Inquiry"
                className="block mt-7 text-center py-2.5 border-2 border-slate-200 rounded-xl text-sm font-semibold text-slate-700 hover:border-slate-300 transition-colors">
                Talk to Us
              </a>
              <p className="text-center text-[11px] text-slate-400 mt-2">We&apos;ll get back within 24 hours</p>
            </div>
          </div>

          <p className="text-sm text-slate-400 mt-8">
            Every signup gets 14 days of full Pro access. No credit card. No catch.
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
