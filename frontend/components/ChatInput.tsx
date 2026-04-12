"use client";
import { useState } from "react";

interface Props {
  onSend: (message: string) => void;
  disabled?: boolean;
}

export default function ChatInput({ onSend, disabled }: Props) {
  const [input, setInput] = useState("");

  function handleSubmit() {
    const text = input.trim();
    if (!text || disabled) return;
    setInput("");
    onSend(text);
  }

  return (
    <div className="px-4 py-3 bg-white border-t border-slate-200 flex gap-2">
      <input
        value={input}
        onChange={(e) => setInput(e.target.value)}
        onKeyDown={(e) => e.key === "Enter" && handleSubmit()}
        placeholder="Ask anything about your brand... (English ya Hindi)"
        disabled={disabled}
        className="flex-1 px-3.5 py-2.5 rounded-lg border-[1.5px] border-slate-200 bg-slate-50 text-[13px] outline-none focus:border-indigo-500 disabled:opacity-50"
      />
      <button onClick={handleSubmit} disabled={disabled || !input.trim()}
        className="px-4 py-2.5 bg-indigo-500 text-white font-bold text-[13px] rounded-lg hover:bg-indigo-600 disabled:opacity-40 transition-colors">
        Send
      </button>
    </div>
  );
}
