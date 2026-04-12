"use client";
import { useState } from "react";
import { timeAgo } from "@/lib/format";
import ConfirmDialog from "./ConfirmDialog";
import type { Conversation } from "@/lib/types";

interface Props {
  conversations: Conversation[];
  activeId: string | null;
  onSelect: (id: string) => void;
  onDelete: (id: string) => void;
  onNew: () => void;
}

export default function ConversationList({ conversations, activeId, onSelect, onDelete, onNew }: Props) {
  const [open, setOpen] = useState(false);
  const [deleteTarget, setDeleteTarget] = useState<string | null>(null);

  function confirmDelete(id: string) {
    setDeleteTarget(id);
  }

  function handleConfirm() {
    if (deleteTarget) onDelete(deleteTarget);
    setDeleteTarget(null);
  }

  return (
    <>
      {/* Mobile toggle button */}
      <button onClick={() => setOpen(!open)}
        className="md:hidden fixed top-[56px] left-0 z-30 bg-white border border-slate-200 rounded-r-lg px-2 py-2 shadow-md">
        <svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" strokeWidth="2" className="text-slate-600">
          {open
            ? <path d="M18 6L6 18M6 6l12 12" />
            : <><path d="M4 6h16M4 12h16M4 18h16" /></>}
        </svg>
      </button>

      {/* Backdrop on mobile */}
      {open && (
        <div className="md:hidden fixed inset-0 z-20 bg-black/30" onClick={() => setOpen(false)} />
      )}

      {/* Sidebar */}
      <div className={`
        w-64 bg-white border-r border-slate-200 flex flex-col h-full shrink-0
        fixed md:relative z-20
        transition-transform duration-200 ease-in-out
        ${open ? "translate-x-0" : "-translate-x-full md:translate-x-0"}
      `}>
        <div className="p-3">
          <button onClick={() => { onNew(); setOpen(false); }}
            className="w-full py-2 bg-indigo-500 text-white font-semibold text-xs rounded-lg hover:bg-indigo-600 transition-colors">
            + New Chat
          </button>
        </div>
        <div className="flex-1 overflow-y-auto">
          {conversations.map((conv) => (
            <div key={conv.id}
              onClick={() => { onSelect(conv.id); setOpen(false); }}
              className={`px-3 py-2.5 cursor-pointer border-l-2 hover:bg-slate-50 group ${
                activeId === conv.id ? "border-l-indigo-500 bg-indigo-50/50" : "border-l-transparent"
              }`}>
              <div className="text-xs text-slate-800 font-medium truncate">
                {conv.last_message || "New conversation"}
              </div>
              <div className="flex items-center justify-between mt-1">
                <span className="text-[10px] text-slate-400">{timeAgo(conv.updated_at)}</span>
                <button onClick={(e) => { e.stopPropagation(); confirmDelete(conv.id); }}
                  className="text-[10px] text-slate-300 hover:text-red-500 opacity-0 group-hover:opacity-100 transition-opacity">
                  Delete
                </button>
              </div>
            </div>
          ))}
          {conversations.length === 0 && (
            <div className="text-center py-12 px-4">
              <div className="text-2xl mb-2">💬</div>
              <p className="text-xs text-slate-500 font-medium">No conversations yet</p>
              <p className="text-[11px] text-slate-400 mt-1">Start a new chat to ask about your brand performance</p>
            </div>
          )}
        </div>
      </div>

      {/* Confirm delete dialog */}
      <ConfirmDialog
        open={!!deleteTarget}
        title="Delete conversation?"
        message="This will permanently delete this conversation and all its messages. This cannot be undone."
        confirmLabel="Delete"
        danger
        onConfirm={handleConfirm}
        onCancel={() => setDeleteTarget(null)}
      />
    </>
  );
}
