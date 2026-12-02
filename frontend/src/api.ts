export type Verdict = "likely_safe" | "suspicious" | "likely_scam";

export interface RedFlag {
  code: string;
  label: string;
  evidence: string;
}

export interface CheckResult {
  id: number;
  probability: number;
  verdict: Verdict;
  suspicious_terms: string[];
  red_flags: RedFlag[];
  model_version: string;
}

export interface CheckSummary {
  id: number;
  text: string;
  probability: number;
  verdict: Verdict;
  user_label: number | null;
  created_at: string;
}

export interface Stats {
  total_checks: number;
  flagged_as_scam: number;
  feedback_count: number;
  feedback_agreement: number | null;
  model_metrics: Record<string, unknown> | null;
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(path, {
    ...init,
    headers: { "Content-Type": "application/json", ...init?.headers },
  });
  if (!res.ok) {
    const body = await res.json().catch(() => null);
    const detail = typeof body?.detail === "string" ? body.detail : `Request failed (${res.status})`;
    throw new Error(detail);
  }
  return (res.status === 204 ? undefined : await res.json()) as T;
}

export const api = {
  check: (text: string) =>
    request<CheckResult>("/api/check", { method: "POST", body: JSON.stringify({ text }) }),
  feedback: (id: number, isScam: boolean) =>
    request<void>(`/api/checks/${id}/feedback`, {
      method: "POST",
      body: JSON.stringify({ is_scam: isScam }),
    }),
  recent: () => request<CheckSummary[]>("/api/checks?limit=10"),
  stats: () => request<Stats>("/api/stats"),
};
