// Agent-layer API client — the Co-Pilot experience (standup, task board, employees).
import { apiJSON, apiFetch } from "./api";

export interface Task {
  id: string;
  title: string;
  detail: string | null;
  phase: string | null;
  owner: string; // agent | founder | approval
  created_by: string;
  assignee: string | null; // employee key when delegated (founder → team)
  status: string; // todo | scheduled | blocked | waiting_approval | done | dismissed
  severity: string | null;
  schedule: string | null; // human recurrence for scheduled tasks
  dedup_key: string;
  created_at: string;
  updated_at: string;
  resolved_at: string | null;
}

export interface Standup {
  headline: string;
  summary: string;
  open_task_count: number;
  critical_count: number;
  pending_approvals: number;
  attribution_headline: string | null;
  generated_at: string;
}

export interface AttributionReport {
  connected: boolean;
  reported_roas: number | null;
  roas_after_rto: number | null;
  contribution_roas: number | null;
  over_attribution: boolean;
  rto_rate: number | null;
  signals: string[];
}

export interface AttributionAnalysis {
  report: AttributionReport;
  headline: string;
  finding: string;
  model: string;
}

export interface MarketScoutReport {
  category: string;
  brand_name: string | null;
  available: boolean;
  headline: string;
  intel: string;
  sources: string[];
  model: string;
}

// Standup may legitimately be absent (none generated yet) — treat 404 as null.
export async function getStandup(): Promise<Standup | null> {
  const resp = await apiFetch("/api/agents/standup");
  if (resp.status === 404) return null;
  if (!resp.ok) {
    const err = await resp.json().catch(() => ({ detail: resp.statusText }));
    throw new Error(err.detail || resp.statusText);
  }
  return resp.json();
}

export function runStandup(): Promise<Standup> {
  return apiJSON<Standup>("/api/agents/standup/run", { method: "POST" });
}

export function getTasks(includeClosed = false): Promise<Task[]> {
  return apiJSON<Task[]>(`/api/agents/tasks?include_closed=${includeClosed}`);
}

export function createTask(input: {
  title: string;
  detail?: string;
  assignee?: string | null;
  severity?: string | null;
}): Promise<Task> {
  return apiJSON<Task>("/api/agents/tasks", {
    method: "POST",
    body: JSON.stringify(input),
  });
}

export function assignTask(id: string, assignee: string | null): Promise<Task> {
  return apiJSON<Task>(`/api/agents/tasks/${id}/assign`, {
    method: "PATCH",
    body: JSON.stringify({ assignee }),
  });
}

export function setTaskStatus(id: string, status: string): Promise<Task> {
  return apiJSON<Task>(`/api/agents/tasks/${id}`, {
    method: "PATCH",
    body: JSON.stringify({ status }),
  });
}

export function approveTask(id: string): Promise<Task> {
  return apiJSON<Task>(`/api/agents/tasks/${id}/approve`, { method: "POST" });
}

export function rejectTask(id: string): Promise<Task> {
  return apiJSON<Task>(`/api/agents/tasks/${id}/reject`, { method: "POST" });
}

export function getAttribution(): Promise<AttributionAnalysis> {
  return apiJSON<AttributionAnalysis>("/api/agents/attribution");
}

export function getMarketScout(): Promise<MarketScoutReport> {
  return apiJSON<MarketScoutReport>("/api/agents/market-scout");
}
