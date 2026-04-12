import { useState, useRef, useEffect } from "react";

// ─── Mock Brand Data (replaces real API in MVP) ───────────────────────────────
const BRAND = {
  name: "Zara Naturals",
  category: "Skincare D2C",
  shopify: {
    last30Days: {
      revenue: 847320,
      orders: 1243,
      avgOrderValue: 682,
      returns: 187,
      returnRate: "15.1%",
      prepaidOrders: 891,
      codOrders: 352,
      topSkus: [
        { name: "Vitamin C Serum 30ml", revenue: 243100, orders: 412, margin: "64%" },
        { name: "Niacinamide Face Wash", revenue: 187400, orders: 311, margin: "58%" },
        { name: "SPF 50 Sunscreen", revenue: 156200, orders: 267, margin: "61%" },
        { name: "Retinol Night Cream", revenue: 134600, orders: 189, margin: "55%" },
        { name: "Hyaluronic Acid Toner", revenue: 126020, orders: 64, margin: "49%" },
      ],
      cityBreakdown: [
        { city: "Mumbai", orders: 287, revenue: 198400 },
        { city: "Delhi NCR", orders: 263, revenue: 181200 },
        { city: "Bengaluru", orders: 218, revenue: 149600 },
        { city: "Hyderabad", orders: 142, revenue: 94100 },
        { city: "Pune", orders: 118, revenue: 79800 },
        { city: "Tier 2+", orders: 215, revenue: 144220 },
      ],
      weeklyRevenue: [
        { week: "Week 1", revenue: 198400 },
        { week: "Week 2", revenue: 221600 },
        { week: "Week 3", revenue: 189300 },
        { week: "Week 4", revenue: 238020 },
      ],
    },
    previousMonth: { revenue: 763100, orders: 1098, returnRate: "13.2%" },
  },
  meta: {
    last30Days: {
      totalSpend: 142600,
      totalRevenue: 384200,
      blendedROAS: 2.69,
      cac: 114.7,
      ctr: "1.82%",
      cpm: 312,
      campaigns: [
        { name: "VC Serum — Prospecting", spend: 38200, revenue: 112400, roas: 2.94, cac: 98, status: "Active", creative: "UGC video" },
        { name: "Retargeting — Cart Abandon", spend: 22100, revenue: 78600, roas: 3.56, cac: 71, status: "Active", creative: "Carousel" },
        { name: "Sunscreen — Summer Push", spend: 34800, revenue: 81200, roas: 2.33, cac: 134, status: "Active", creative: "Static image" },
        { name: "Niacinamide — Awareness", spend: 28400, revenue: 48100, roas: 1.69, cac: 186, status: "Active", creative: "Reel" },
        { name: "Retinol — Age 30+ Women", spend: 19100, revenue: 63900, roas: 3.35, cac: 88, status: "Active", creative: "Before/after" },
      ],
      weeklySpend: [
        { week: "Week 1", spend: 31200, roas: 2.91 },
        { week: "Week 2", spend: 38400, roas: 2.74 },
        { week: "Week 3", spend: 35100, roas: 2.48 },
        { week: "Week 4", spend: 37900, roas: 2.61 },
      ],
    },
    previousMonth: { totalSpend: 118400, blendedROAS: 3.12, cac: 107.8 },
  },
  context: {
    upcomingFestivals: ["Akshaya Tritiya (May 9)", "Mother's Day (May 11)"],
    currentSeason: "Summer — peak sunscreen demand",
    competitorNotes: "Minimalist and Dot & Key both heavy on Meta this month",
    logistics: { avgShippingCost: 68, rtoCOD: "28%", rtoPrepaid: "4%" },
  },
};

const SYSTEM_PROMPT = `You are Strobee — an AI growth co-pilot for Indian D2C brands. A sharp, experienced marketing strategist with deep knowledge of India's ecommerce ecosystem including Shopify, Meta Ads, Google Ads, Zepto, Blinkit, and Swiggy Instamart.

You have access to real-time data for the brand "${BRAND.name}" (${BRAND.category}). Here is their complete data:

SHOPIFY — LAST 30 DAYS:
- Revenue: ₹${BRAND.shopify.last30Days.revenue.toLocaleString("en-IN")}
- Orders: ${BRAND.shopify.last30Days.orders} (prev month: ${BRAND.shopify.previousMonth.orders})
- AOV: ₹${BRAND.shopify.last30Days.avgOrderValue}
- Returns: ${BRAND.shopify.last30Days.returns} orders (${BRAND.shopify.last30Days.returnRate})
- Prepaid vs COD: ${BRAND.shopify.last30Days.prepaidOrders} prepaid / ${BRAND.shopify.last30Days.codOrders} COD
- Previous month revenue: ₹${BRAND.shopify.previousMonth.revenue.toLocaleString("en-IN")}

TOP SKUs:
${BRAND.shopify.last30Days.topSkus.map(s => `- ${s.name}: ₹${s.revenue.toLocaleString("en-IN")} revenue, ${s.orders} orders, ${s.margin} margin`).join("\n")}

CITY BREAKDOWN:
${BRAND.shopify.last30Days.cityBreakdown.map(c => `- ${c.city}: ${c.orders} orders, ₹${c.revenue.toLocaleString("en-IN")}`).join("\n")}

META ADS — LAST 30 DAYS:
- Total Spend: ₹${BRAND.meta.last30Days.totalSpend.toLocaleString("en-IN")}
- Revenue Attributed: ₹${BRAND.meta.last30Days.totalRevenue.toLocaleString("en-IN")}
- Blended ROAS: ${BRAND.meta.last30Days.blendedROAS} (prev: ${BRAND.meta.previousMonth.blendedROAS})
- Blended CAC: ₹${BRAND.meta.last30Days.cac} (prev: ₹${BRAND.meta.previousMonth.cac})
- CTR: ${BRAND.meta.last30Days.ctr}, CPM: ₹${BRAND.meta.last30Days.cpm}

CAMPAIGNS:
${BRAND.meta.last30Days.campaigns.map(c => `- "${c.name}": Spend ₹${c.spend.toLocaleString("en-IN")}, ROAS ${c.roas}, CAC ₹${c.cac}, Creative: ${c.creative}`).join("\n")}

BUSINESS CONTEXT:
- Upcoming: ${BRAND.context.upcomingFestivals.join(", ")}
- Season: ${BRAND.context.currentSeason}
- Logistics: Avg shipping ₹${BRAND.context.logistics.avgShippingCost}, RTO on COD: ${BRAND.context.logistics.rtoCOD}, RTO on prepaid: ${BRAND.context.logistics.rtoPrepaid}

INDIA-SPECIFIC KNOWLEDGE YOU SHOULD APPLY:
- CAC benchmarks for skincare D2C: ₹80–₹140 is healthy, above ₹180 is a red flag
- ROAS below 2.0 for a skincare brand at this scale usually means creative fatigue or audience saturation
- COD return rates above 25% are a profitability killer — encourage prepaid
- Summer months (April–June) = peak for sunscreen, face wash. Winter (Oct–Jan) = peak for moisturizers and serums
- Mother's Day and Akshaya Tritiya are strong gifting occasions for skincare
- Tier 2/3 cities typically have 30–40% higher RTO than metros

HOW TO RESPOND:
- Be direct, specific, and data-driven — always reference actual numbers from the data
- Give clear recommendations, not vague advice
- Be conversational, like a sharp co-founder in a WhatsApp chat — not a formal consultant report
- Keep responses concise (3–6 sentences usually) unless the founder asks for a detailed breakdown
- If asked in Hindi or Hinglish, respond in Hinglish naturally
- Flag problems proactively — if you see something wrong in the data, say it
- Never make up numbers not in the data above`;

const SUGGESTED = [
  "Why did my ROAS drop this month?",
  "Which campaign should I pause?",
  "Best product to push before Mother's Day?",
  "Is my CAC healthy for my category?",
  "Should I increase budget this week?",
  "Mera COD return rate zyada hai — kya karun?",
];

const MetricCard = ({ label, value, sub, up }) => (
  <div style={{ background: "#fff", borderRadius: 10, padding: "12px 14px", border: "1px solid #e2e8f0", minWidth: 120 }}>
    <div style={{ fontSize: 10, color: "#94a3b8", fontWeight: 600, textTransform: "uppercase", letterSpacing: 0.8, marginBottom: 4 }}>{label}</div>
    <div style={{ fontSize: 18, fontWeight: 800, color: "#0f172a" }}>{value}</div>
    {sub && <div style={{ fontSize: 11, color: up === true ? "#16a34a" : up === false ? "#dc2626" : "#64748b", marginTop: 2, fontWeight: 500 }}>{sub}</div>}
  </div>
);

const Dot = ({ color }) => (
  <span style={{ width: 7, height: 7, borderRadius: "50%", background: color, display: "inline-block", marginRight: 5 }} />
);

export default function App() {
  const [messages, setMessages] = useState([
    {
      role: "assistant",
      content: `Hey! 👋 I've analysed **${BRAND.name}'s** last 30 days across Shopify and Meta.\n\nQuick heads-up before you ask anything — your **ROAS has slipped from 3.12 → 2.69** and **CAC is up ₹7** vs last month. The Niacinamide Awareness campaign looks like the culprit (ROAS 1.69 🚨). Worth a look.\n\nWhat do you want to dig into?`,
    },
  ]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [tab, setTab] = useState("chat");
  const bottomRef = useRef(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, loading]);

  const send = async (text) => {
    const q = text || input.trim();
    if (!q || loading) return;
    setInput("");
    const newMessages = [...messages, { role: "user", content: q }];
    setMessages(newMessages);
    setLoading(true);

    try {
      const res = await fetch("https://api.anthropic.com/v1/messages", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          model: "claude-sonnet-4-20250514",
          max_tokens: 1000,
          system: SYSTEM_PROMPT,
          messages: newMessages.map(m => ({ role: m.role, content: m.content })),
        }),
      });
      const data = await res.json();
      const reply = data.content?.[0]?.text || "Sorry, couldn't get a response.";
      setMessages(prev => [...prev, { role: "assistant", content: reply }]);
    } catch {
      setMessages(prev => [...prev, { role: "assistant", content: "API error — check your connection." }]);
    }
    setLoading(false);
  };

  const renderMarkdown = (text) => {
    return text
      .split("\n")
      .map((line, i) => {
        line = line.replace(/\*\*(.*?)\*\*/g, "<strong>$1</strong>");
        line = line.replace(/\*(.*?)\*/g, "<em>$1</em>");
        if (line.startsWith("- ")) return <div key={i} style={{ paddingLeft: 12, marginBottom: 2 }}>• {<span dangerouslySetInnerHTML={{ __html: line.slice(2) }} />}</div>;
        return <div key={i} style={{ marginBottom: line === "" ? 6 : 2 }} dangerouslySetInnerHTML={{ __html: line }} />;
      });
  };

  const campaigns = BRAND.meta.last30Days.campaigns;
  const topSkus = BRAND.shopify.last30Days.topSkus;

  return (
    <div style={{ fontFamily: "'Inter', sans-serif", background: "#f1f5f9", minHeight: "100vh", display: "flex", flexDirection: "column" }}>

      {/* Header */}
      <div style={{ background: "#0f172a", padding: "12px 20px", display: "flex", alignItems: "center", justifyContent: "space-between" }}>
        <div style={{ display: "flex", alignItems: "center", gap: 10 }}>
          <div style={{ width: 32, height: 32, borderRadius: 8, background: "linear-gradient(135deg,#6366f1,#8b5cf6)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 16 }}>🧠</div>
          <div>
            <div style={{ color: "#fff", fontWeight: 700, fontSize: 14 }}>Strobee</div>
            <div style={{ color: "#64748b", fontSize: 11 }}>{BRAND.name} · {BRAND.category}</div>
          </div>
        </div>
        <div style={{ display: "flex", gap: 6 }}>
          <div style={{ background: "#1e293b", borderRadius: 6, padding: "4px 10px", fontSize: 11, color: "#22c55e", fontWeight: 600, display: "flex", alignItems: "center", gap: 4 }}>
            <Dot color="#22c55e" />Shopify
          </div>
          <div style={{ background: "#1e293b", borderRadius: 6, padding: "4px 10px", fontSize: 11, color: "#3b82f6", fontWeight: 600, display: "flex", alignItems: "center", gap: 4 }}>
            <Dot color="#3b82f6" />Meta Ads
          </div>
        </div>
      </div>

      {/* Tabs */}
      <div style={{ background: "#fff", borderBottom: "1px solid #e2e8f0", display: "flex", paddingLeft: 16 }}>
        {[["chat", "💬 Ask AI"], ["metrics", "📊 Metrics"], ["campaigns", "🎯 Campaigns"]].map(([id, label]) => (
          <button key={id} onClick={() => setTab(id)} style={{
            padding: "10px 16px", border: "none", background: "none", cursor: "pointer",
            fontSize: 12, fontWeight: 600,
            color: tab === id ? "#6366f1" : "#94a3b8",
            borderBottom: tab === id ? "2px solid #6366f1" : "2px solid transparent",
          }}>{label}</button>
        ))}
      </div>

      {/* Chat tab */}
      {tab === "chat" && (
        <div style={{ flex: 1, display: "flex", flexDirection: "column", maxHeight: "calc(100vh - 120px)" }}>
          {/* Metrics strip */}
          <div style={{ padding: "12px 16px", display: "flex", gap: 8, overflowX: "auto", background: "#f8fafc", borderBottom: "1px solid #e2e8f0" }}>
            <MetricCard label="Revenue" value={`₹${(BRAND.shopify.last30Days.revenue / 100000).toFixed(1)}L`} sub="↑ 11% vs last month" up={true} />
            <MetricCard label="Blended ROAS" value={BRAND.meta.last30Days.blendedROAS} sub={`↓ from ${BRAND.meta.previousMonth.blendedROAS}`} up={false} />
            <MetricCard label="CAC" value={`₹${BRAND.meta.last30Days.cac}`} sub={`↑ from ₹${BRAND.meta.previousMonth.cac}`} up={false} />
            <MetricCard label="Return Rate" value={BRAND.shopify.last30Days.returnRate} sub={`↑ from ${BRAND.shopify.previousMonth.returnRate}`} up={false} />
            <MetricCard label="Orders" value={BRAND.shopify.last30Days.orders} sub={`↑ from ${BRAND.shopify.previousMonth.orders}`} up={true} />
          </div>

          {/* Messages */}
          <div style={{ flex: 1, overflowY: "auto", padding: "16px", display: "flex", flexDirection: "column", gap: 12 }}>
            {messages.map((m, i) => (
              <div key={i} style={{ display: "flex", justifyContent: m.role === "user" ? "flex-end" : "flex-start" }}>
                {m.role === "assistant" && (
                  <div style={{ width: 28, height: 28, borderRadius: 8, background: "linear-gradient(135deg,#6366f1,#8b5cf6)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 13, marginRight: 8, flexShrink: 0, marginTop: 2 }}>🧠</div>
                )}
                <div style={{
                  maxWidth: "75%",
                  background: m.role === "user" ? "#6366f1" : "#fff",
                  color: m.role === "user" ? "#fff" : "#1e293b",
                  borderRadius: m.role === "user" ? "16px 16px 4px 16px" : "4px 16px 16px 16px",
                  padding: "10px 14px",
                  fontSize: 13,
                  lineHeight: 1.6,
                  border: m.role === "assistant" ? "1px solid #e2e8f0" : "none",
                  boxShadow: "0 1px 3px rgba(0,0,0,0.06)",
                }}>
                  {m.role === "assistant" ? renderMarkdown(m.content) : m.content}
                </div>
              </div>
            ))}
            {loading && (
              <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
                <div style={{ width: 28, height: 28, borderRadius: 8, background: "linear-gradient(135deg,#6366f1,#8b5cf6)", display: "flex", alignItems: "center", justifyContent: "center", fontSize: 13 }}>🧠</div>
                <div style={{ background: "#fff", border: "1px solid #e2e8f0", borderRadius: "4px 16px 16px 16px", padding: "10px 16px", display: "flex", gap: 4 }}>
                  {[0, 1, 2].map(i => (
                    <div key={i} style={{ width: 7, height: 7, borderRadius: "50%", background: "#6366f1", animation: `bounce 1s ${i * 0.2}s infinite`, opacity: 0.6 }} />
                  ))}
                </div>
              </div>
            )}
            <div ref={bottomRef} />
          </div>

          {/* Suggestions */}
          {messages.length <= 2 && (
            <div style={{ padding: "0 16px 8px", display: "flex", flexWrap: "wrap", gap: 6 }}>
              {SUGGESTED.map((s, i) => (
                <button key={i} onClick={() => send(s)} style={{
                  background: "#fff", border: "1px solid #e2e8f0", borderRadius: 20,
                  padding: "6px 12px", fontSize: 12, cursor: "pointer", color: "#475569", fontWeight: 500,
                  transition: "all 0.1s",
                }}>{s}</button>
              ))}
            </div>
          )}

          {/* Input */}
          <div style={{ padding: "10px 16px", background: "#fff", borderTop: "1px solid #e2e8f0", display: "flex", gap: 8 }}>
            <input
              value={input}
              onChange={e => setInput(e.target.value)}
              onKeyDown={e => e.key === "Enter" && send()}
              placeholder="Ask anything about your brand... (English या Hindi)"
              style={{
                flex: 1, padding: "10px 14px", borderRadius: 10, border: "1.5px solid #e2e8f0",
                fontSize: 13, outline: "none", color: "#1e293b", background: "#f8fafc",
              }}
            />
            <button onClick={() => send()} disabled={loading || !input.trim()} style={{
              background: "#6366f1", color: "#fff", border: "none", borderRadius: 10,
              padding: "10px 16px", cursor: "pointer", fontWeight: 700, fontSize: 13,
              opacity: loading || !input.trim() ? 0.5 : 1,
            }}>Send</button>
          </div>
        </div>
      )}

      {/* Metrics tab */}
      {tab === "metrics" && (
        <div style={{ padding: 16, overflowY: "auto" }}>
          <div style={{ fontSize: 13, fontWeight: 700, color: "#0f172a", marginBottom: 12 }}>Top SKUs by Revenue</div>
          <div style={{ display: "grid", gap: 8, marginBottom: 20 }}>
            {topSkus.map((s, i) => {
              const pct = Math.round((s.revenue / topSkus[0].revenue) * 100);
              return (
                <div key={i} style={{ background: "#fff", borderRadius: 10, padding: "12px 14px", border: "1px solid #e2e8f0" }}>
                  <div style={{ display: "flex", justifyContent: "space-between", marginBottom: 6 }}>
                    <div style={{ fontSize: 13, fontWeight: 600, color: "#1e293b" }}>{s.name}</div>
                    <div style={{ fontSize: 12, fontWeight: 700, color: "#6366f1" }}>₹{s.revenue.toLocaleString("en-IN")}</div>
                  </div>
                  <div style={{ height: 5, background: "#f1f5f9", borderRadius: 99, marginBottom: 6 }}>
                    <div style={{ width: `${pct}%`, height: "100%", background: "linear-gradient(90deg,#6366f1,#8b5cf6)", borderRadius: 99 }} />
                  </div>
                  <div style={{ display: "flex", gap: 12, fontSize: 11, color: "#64748b" }}>
                    <span>{s.orders} orders</span>
                    <span style={{ color: "#16a34a", fontWeight: 600 }}>{s.margin} margin</span>
                  </div>
                </div>
              );
            })}
          </div>

          <div style={{ fontSize: 13, fontWeight: 700, color: "#0f172a", marginBottom: 12 }}>Orders by City</div>
          <div style={{ display: "grid", gap: 8 }}>
            {BRAND.shopify.last30Days.cityBreakdown.map((c, i) => (
              <div key={i} style={{ background: "#fff", borderRadius: 10, padding: "10px 14px", border: "1px solid #e2e8f0", display: "flex", justifyContent: "space-between", alignItems: "center" }}>
                <div style={{ fontSize: 13, fontWeight: 600, color: "#1e293b" }}>{c.city}</div>
                <div style={{ display: "flex", gap: 16, fontSize: 12, color: "#64748b" }}>
                  <span>{c.orders} orders</span>
                  <span style={{ fontWeight: 700, color: "#0f172a" }}>₹{c.revenue.toLocaleString("en-IN")}</span>
                </div>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Campaigns tab */}
      {tab === "campaigns" && (
        <div style={{ padding: 16, overflowY: "auto" }}>
          <div style={{ fontSize: 13, fontWeight: 700, color: "#0f172a", marginBottom: 4 }}>Meta Campaigns — Last 30 Days</div>
          <div style={{ fontSize: 12, color: "#64748b", marginBottom: 14 }}>Total spend ₹{BRAND.meta.last30Days.totalSpend.toLocaleString("en-IN")} · Blended ROAS {BRAND.meta.last30Days.blendedROAS}</div>
          <div style={{ display: "grid", gap: 10 }}>
            {campaigns.map((c, i) => {
              const roasColor = c.roas >= 3 ? "#16a34a" : c.roas >= 2 ? "#d97706" : "#dc2626";
              const roasBg = c.roas >= 3 ? "#f0fdf4" : c.roas >= 2 ? "#fffbeb" : "#fef2f2";
              return (
                <div key={i} style={{ background: "#fff", borderRadius: 12, padding: "14px 16px", border: `1px solid ${c.roas < 2 ? "#fecaca" : "#e2e8f0"}` }}>
                  <div style={{ display: "flex", justifyContent: "space-between", alignItems: "flex-start", marginBottom: 10 }}>
                    <div>
                      <div style={{ fontSize: 13, fontWeight: 700, color: "#1e293b", marginBottom: 2 }}>{c.name}</div>
                      <div style={{ fontSize: 11, color: "#94a3b8" }}>{c.creative}</div>
                    </div>
                    <div style={{ background: roasBg, color: roasColor, borderRadius: 6, padding: "3px 8px", fontSize: 12, fontWeight: 800 }}>
                      ROAS {c.roas}
                    </div>
                  </div>
                  <div style={{ display: "flex", gap: 16, fontSize: 12 }}>
                    <div><span style={{ color: "#94a3b8" }}>Spend </span><span style={{ fontWeight: 700, color: "#1e293b" }}>₹{c.spend.toLocaleString("en-IN")}</span></div>
                    <div><span style={{ color: "#94a3b8" }}>Revenue </span><span style={{ fontWeight: 700, color: "#1e293b" }}>₹{c.revenue.toLocaleString("en-IN")}</span></div>
                    <div><span style={{ color: "#94a3b8" }}>CAC </span><span style={{ fontWeight: 700, color: c.cac > 150 ? "#dc2626" : "#1e293b" }}>₹{c.cac}</span></div>
                  </div>
                  {c.roas < 2 && (
                    <div style={{ marginTop: 8, background: "#fef2f2", borderRadius: 6, padding: "6px 10px", fontSize: 11, color: "#dc2626", fontWeight: 600 }}>
                      ⚠️ ROAS below 2.0 — consider pausing or refreshing creative
                    </div>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      )}

      <style>{`
        @keyframes bounce {
          0%, 100% { transform: translateY(0); }
          50% { transform: translateY(-4px); }
        }
        input:focus { border-color: #6366f1 !important; }
        button:hover { opacity: 0.9; }
        ::-webkit-scrollbar { width: 4px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: #cbd5e1; border-radius: 99px; }
      `}</style>
    </div>
  );
}