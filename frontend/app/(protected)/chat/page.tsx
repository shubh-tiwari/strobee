"use client";
import { useState, useRef, useEffect, useCallback } from "react";
import ConversationList from "@/components/ConversationList";
import ChatMessage from "@/components/ChatMessage";
import ChatInput from "@/components/ChatInput";
import SuggestedQuestions from "@/components/SuggestedQuestions";
import BouncingDots from "@/components/BouncingDots";
import MetricsStrip from "@/components/MetricsStrip";
import AlertBanner from "@/components/AlertBanner";
import { useSSE } from "@/lib/hooks/useSSE";
import { useUnified } from "@/lib/hooks/useUnified";
import { useConversations } from "@/lib/hooks/useConversations";
import { usePlan } from "@/lib/hooks/usePlan";
import type { ChatMessage as ChatMsgType, TaskAction } from "@/lib/types";
import Link from "next/link";

export default function ChatPage() {
  const [messages, setMessages] = useState<ChatMsgType[]>([]);
  const [conversationId, setConversationId] = useState<string | null>(null);
  const [streaming, setStreaming] = useState(false);
  const [limitReached, setLimitReached] = useState(false);
  const [taskActions, setTaskActions] = useState<TaskAction[]>([]);
  const bottomRef = useRef<HTMLDivElement>(null);
  const { send } = useSSE();
  const { data: unified } = useUnified(30);
  const { conversations, refetch: refetchConvos, remove: removeConvo } = useConversations();
  const { plan, refetch: refetchPlan } = usePlan();

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streaming]);

  const handleSend = useCallback(
    (text: string) => {
      setLimitReached(false);
      setTaskActions([]);
      const userMsg: ChatMsgType = { role: "user", content: text };
      setMessages((prev) => [...prev, userMsg]);
      setStreaming(true);

      let assistantContent = "";

      send(text, 30, conversationId, {
        onConversationId: (id) => setConversationId(id),
        onText: (chunk) => {
          assistantContent += chunk;
          setMessages((prev) => {
            const updated = [...prev];
            const last = updated[updated.length - 1];
            if (last?.role === "assistant") {
              updated[updated.length - 1] = { ...last, content: assistantContent };
            } else {
              updated.push({ role: "assistant", content: assistantContent });
            }
            return updated;
          });
        },
        onTaskAction: (a) => setTaskActions((prev) => [...prev, a]),
        onDone: () => {
          setStreaming(false);
          refetchConvos();
          refetchPlan();
        },
        onError: (msg) => {
          const isLimit = msg.includes("limit reached") || msg.includes("429");
          if (isLimit) setLimitReached(true);
          setMessages((prev) => [
            ...prev,
            { role: "assistant", content: isLimit
              ? `You've hit your daily message limit. Upgrade your plan for more messages.`
              : `Error: ${msg}` },
          ]);
          setStreaming(false);
        },
      });
    },
    [conversationId, send, refetchConvos, refetchPlan]
  );

  function handleNewChat() {
    setMessages([]);
    setConversationId(null);
    setLimitReached(false);
  }

  function handleSelectConversation(id: string) {
    setConversationId(id);
    setMessages([]);
    setLimitReached(false);
  }

  return (
    <div className="flex h-full">
      {/* Sidebar */}
      <ConversationList
        conversations={conversations}
        activeId={conversationId}
        onSelect={handleSelectConversation}
        onDelete={(id) => {
          removeConvo(id);
          if (id === conversationId) handleNewChat();
        }}
        onNew={handleNewChat}
      />

      {/* Main chat area */}
      <div className="flex-1 flex flex-col min-w-0">
        {/* Metrics strip */}
        <MetricsStrip metrics={unified?.metrics || null} />

        {/* Plan bar */}
        {plan && (
          <div className="px-4 py-1.5 bg-slate-50 border-b border-slate-200 flex items-center justify-between text-xs text-slate-500">
            {plan.plan === "expired" ? (
              <>
                <span>Trial ended — upgrade to keep going</span>
                <span className="text-amber-600 font-semibold cursor-pointer hover:text-amber-700">
                  Pro ₹3,000/mo
                </span>
              </>
            ) : plan.plan === "trial" ? (
              <>
                <span>Trial — {plan.trial_days_left ?? 0} days left</span>
                <span className="text-slate-400">Full access</span>
              </>
            ) : (
              <span>Pro plan <span className="text-slate-400">— unlimited</span></span>
            )}
          </div>
        )}

        {/* Alert banner */}
        {unified?.alerts && <AlertBanner alerts={unified.alerts} />}

        {/* Messages */}
        <div className="flex-1 overflow-y-auto px-4 py-4 flex flex-col gap-3">
          {messages.length === 0 && !streaming && (
            <div className="flex-1 flex items-center justify-center">
              <div className="text-center max-w-lg px-4">
                <div className="w-14 h-14 rounded-2xl bg-gradient-to-br from-amber-400 to-orange-500 flex items-center justify-center mx-auto mb-4 shadow-lg shadow-amber-200">
                  <svg width="32" height="32" viewBox="0 0 64 64" fill="none" xmlns="http://www.w3.org/2000/svg">
                    <ellipse cx="20" cy="22" rx="12" ry="8" fill="white" fillOpacity="0.7" transform="rotate(-20 20 22)" />
                    <ellipse cx="44" cy="22" rx="12" ry="8" fill="white" fillOpacity="0.7" transform="rotate(20 44 22)" />
                    <ellipse cx="32" cy="36" rx="13" ry="17" fill="#1e293b" />
                    <rect x="19" y="30" width="26" height="4" rx="2" fill="#fbbf24" />
                    <rect x="19" y="38" width="26" height="4" rx="2" fill="#fbbf24" />
                    <rect x="21" y="46" width="22" height="3" rx="1.5" fill="#fbbf24" />
                    <circle cx="27" cy="25" r="3" fill="white" />
                    <circle cx="37" cy="25" r="3" fill="white" />
                    <circle cx="27.5" cy="25.5" r="1.5" fill="#1e293b" />
                    <circle cx="37.5" cy="25.5" r="1.5" fill="#1e293b" />
                    <line x1="28" y1="19" x2="24" y2="11" stroke="#1e293b" strokeWidth="2" strokeLinecap="round" />
                    <line x1="36" y1="19" x2="40" y2="11" stroke="#1e293b" strokeWidth="2" strokeLinecap="round" />
                    <circle cx="24" cy="10" r="2" fill="#fbbf24" />
                    <circle cx="40" cy="10" r="2" fill="#fbbf24" />
                    <line x1="32" y1="53" x2="32" y2="58" stroke="#1e293b" strokeWidth="2" strokeLinecap="round" />
                  </svg>
                </div>
                <h2 className="text-lg font-bold text-slate-800">
                  Hey! I&apos;m Strobee
                </h2>
                <p className="text-sm text-slate-500 mt-2 leading-relaxed">
                  I can see all your connected platforms and reason across them.
                  Ask me anything — in English or Hinglish.
                </p>

                <div className="grid grid-cols-1 sm:grid-cols-2 gap-2 mt-6 text-left">
                  <div className="bg-white border border-slate-200 rounded-lg px-3 py-2.5">
                    <div className="text-[11px] font-semibold text-indigo-500 mb-0.5">Cross-Channel</div>
                    <div className="text-xs text-slate-600">&quot;What&apos;s my true ROAS after RTO losses?&quot;</div>
                  </div>
                  <div className="bg-white border border-slate-200 rounded-lg px-3 py-2.5">
                    <div className="text-[11px] font-semibold text-emerald-500 mb-0.5">Diagnostics</div>
                    <div className="text-xs text-slate-600">&quot;Why is my CAC increasing this month?&quot;</div>
                  </div>
                  <div className="bg-white border border-slate-200 rounded-lg px-3 py-2.5">
                    <div className="text-[11px] font-semibold text-amber-500 mb-0.5">Logistics</div>
                    <div className="text-xs text-slate-600">&quot;Which courier should I switch away from?&quot;</div>
                  </div>
                  <div className="bg-white border border-slate-200 rounded-lg px-3 py-2.5">
                    <div className="text-[11px] font-semibold text-rose-500 mb-0.5">Strategy</div>
                    <div className="text-xs text-slate-600">&quot;How should I prepare for Diwali season?&quot;</div>
                  </div>
                </div>
              </div>
            </div>
          )}

          {messages.map((msg, i) => (
            <ChatMessage key={i} role={msg.role} content={msg.content} />
          ))}

          {taskActions.length > 0 && (
            <div className="self-start max-w-md w-full rounded-2xl border border-accent/30 bg-accent/5 px-3.5 py-2.5">
              <div className="text-[10px] font-bold uppercase tracking-wider text-accent mb-1.5">
                ✓ Updated your Desk
              </div>
              <ul className="space-y-1">
                {taskActions.map((a, i) => (
                  <li key={i} className="text-xs text-ink">
                    <span className="font-medium">{a.title}</span>
                    {a.assignee && <span className="text-muted"> → {a.assignee.replace(/_/g, " ")}</span>}
                    {a.schedule && <span className="text-muted"> · {a.schedule}</span>}
                    {(a.action === "done" || a.action === "dismissed") && (
                      <span className="text-muted"> · {a.action}</span>
                    )}
                  </li>
                ))}
              </ul>
              <Link href="/desk" className="inline-block mt-1.5 text-[11px] font-semibold text-accent hover:text-accent-strong">
                Open The Desk →
              </Link>
            </div>
          )}

          {streaming && messages[messages.length - 1]?.role !== "assistant" && (
            <BouncingDots />
          )}

          <div ref={bottomRef} />
        </div>

        {/* Suggestions (only on empty/new chat) */}
        {messages.length <= 2 && !streaming && (
          <SuggestedQuestions onSelect={handleSend} />
        )}

        {/* Input */}
        <ChatInput onSend={handleSend} disabled={streaming || limitReached} />
      </div>
    </div>
  );
}
