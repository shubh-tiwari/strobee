"use client";
import { useCallback, useRef } from "react";
import { getAccessToken } from "../auth";
import type { ChatSSEEvent, TaskAction } from "../types";

const API_BASE = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

interface SSECallbacks {
  onConversationId?: (id: string) => void;
  onAlerts?: (count: number, critical: number) => void;
  onModel?: (model: string) => void;
  onText?: (chunk: string) => void;
  onTaskAction?: (action: TaskAction) => void;
  onDone?: () => void;
  onError?: (msg: string) => void;
}

export function useSSE() {
  const abortRef = useRef<AbortController | null>(null);

  const send = useCallback(
    async (
      message: string,
      days: number,
      conversationId: string | null,
      callbacks: SSECallbacks
    ) => {
      // Cancel any existing stream
      abortRef.current?.abort();
      const controller = new AbortController();
      abortRef.current = controller;

      const token = getAccessToken();
      const resp = await fetch(`${API_BASE}/api/chat/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify({
          message,
          days,
          conversation_id: conversationId,
        }),
        signal: controller.signal,
      });

      if (resp.status === 429) {
        const err = await resp.json().catch(() => ({ detail: "Daily message limit reached" }));
        callbacks.onError?.(err.detail || "Daily message limit reached. Upgrade your plan.");
        return;
      }

      if (resp.status === 403) {
        const err = await resp.json().catch(() => ({ detail: "Chat requires a Pro plan" }));
        callbacks.onError?.(err.detail || "Chat is available on the Pro plan. Upgrade to ask questions.");
        return;
      }

      if (!resp.ok || !resp.body) {
        callbacks.onError?.("Failed to connect to chat");
        return;
      }

      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let buffer = "";

      try {
        while (true) {
          const { done, value } = await reader.read();
          if (done) break;

          buffer += decoder.decode(value, { stream: true });
          const lines = buffer.split("\n\n");
          buffer = lines.pop() || "";

          for (const line of lines) {
            const trimmed = line.trim();
            if (!trimmed.startsWith("data: ")) continue;
            try {
              const event: ChatSSEEvent = JSON.parse(trimmed.slice(6));
              switch (event.type) {
                case "conversation_id":
                  callbacks.onConversationId?.(event.id!);
                  break;
                case "alerts":
                  callbacks.onAlerts?.(event.count || 0, event.critical || 0);
                  break;
                case "model":
                  callbacks.onModel?.(event.model || "");
                  break;
                case "text":
                  callbacks.onText?.(event.content || "");
                  break;
                case "task_action":
                  callbacks.onTaskAction?.({
                    action: event.action || "created",
                    title: event.title || "",
                    assignee: event.assignee,
                    schedule: event.schedule,
                  });
                  break;
                case "error":
                  callbacks.onError?.(event.content || "Unknown error");
                  break;
                case "done":
                  callbacks.onDone?.();
                  break;
              }
            } catch {
              // skip malformed events
            }
          }
        }
      } catch (e: any) {
        if (e.name !== "AbortError") {
          callbacks.onError?.(e.message);
        }
      }
    },
    []
  );

  const cancel = useCallback(() => {
    abortRef.current?.abort();
  }, []);

  return { send, cancel };
}
