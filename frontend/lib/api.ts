import type {
  AIStatus,
  AdminOverview,
  AgentStep,
  AuthUser,
  HandoverStatus,
  MatchDetail,
  MatchNote,
  MatchSummary,
  NotificationItem,
  ReportItem,
  SemanticSearchResult,
  VerificationResult,
  VerificationStart,
  VisionAnalysis,
} from "./types";

const configuredApiBase = process.env.NEXT_PUBLIC_API_BASE?.trim();
export const API_BASE = configuredApiBase
  ? configuredApiBase === "/"
    ? ""
    : configuredApiBase.replace(/\/$/, "")
  : typeof window !== "undefined" &&
      window.location.hostname !== "localhost" &&
      window.location.hostname !== "127.0.0.1"
    ? ""
    : "http://localhost:8000";

const TOKEN_KEY = "khojai_auth_token";
const USER_KEY = "khojai_auth_user";

export function getStoredToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function getStoredUser(): AuthUser | null {
  if (typeof window === "undefined") return null;
  const raw = window.localStorage.getItem(USER_KEY);
  if (!raw) return null;
  try {
    return JSON.parse(raw) as AuthUser;
  } catch {
    return null;
  }
}

export function setStoredAuth(token: string, user: AuthUser): void {
  if (typeof window === "undefined") return;
  window.localStorage.setItem(TOKEN_KEY, token);
  window.localStorage.setItem(USER_KEY, JSON.stringify(user));
  window.dispatchEvent(new Event("khojai-auth-changed"));
}

export function clearStoredAuth(): void {
  if (typeof window === "undefined") return;
  window.localStorage.removeItem(TOKEN_KEY);
  window.localStorage.removeItem(USER_KEY);
  window.dispatchEvent(new Event("khojai-auth-changed"));
}

async function apiFetch<T>(path: string, init: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(init.headers);
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }
  if (!(init.body instanceof FormData) && !headers.has("Content-Type")) {
    headers.set("Content-Type", "application/json");
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  });

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    try {
      const errBody = await res.json();
      message = errBody.detail || message;
    } catch {
      // ignore non-json body
    }
    throw new Error(message);
  }
  return (await res.json()) as T;
}

export function resolveMediaUrl(url?: string | null): string | null {
  if (!url) return null;
  if (url.startsWith("http://") || url.startsWith("https://") || url.startsWith("/demo/")) {
    return url;
  }
  if (url.startsWith("/uploads/")) {
    return `${API_BASE}${url}`;
  }
  return url;
}

export const api = {
  register(name: string, email: string, password: string) {
    return apiFetch<{ access_token: string; user: AuthUser }>("/api/auth/register", {
      method: "POST",
      body: JSON.stringify({ name, email, password }),
    });
  },

  login(email: string, password: string) {
    return apiFetch<{ access_token: string; user: AuthUser }>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    });
  },

  demoLogin(email: string, name?: string) {
    return apiFetch<{ access_token: string; user: AuthUser }>("/api/auth/demo-login", {
      method: "POST",
      body: JSON.stringify({ email, name }),
    });
  },

  analyseVision(description: string, file?: File | null) {
    const form = new FormData();
    form.append("description", description);
    if (file) {
      form.append("file", file);
    }
    return apiFetch<VisionAnalysis>("/api/vision/analyse", {
      method: "POST",
      body: form,
    });
  },

  listPublicReports(params?: { report_type?: "lost" | "found"; category?: string; q?: string }) {
    const query = new URLSearchParams();
    if (params?.report_type) query.set("report_type", params.report_type);
    if (params?.category) query.set("category", params.category);
    if (params?.q) query.set("q", params.q);
    const suffix = query.toString() ? `?${query.toString()}` : "";
    return apiFetch<ReportItem[]>(`/api/reports/public${suffix}`);
  },

  listMyReports() {
    return apiFetch<ReportItem[]>("/api/reports/mine");
  },

  createReport(payload: {
    type: "lost" | "found";
    category: string;
    colour?: string;
    brand?: string;
    ocr_text?: string;
    distinctive_features: string[];
    description?: string;
    image_url?: string | null;
    zone: string;
    lat?: number;
    lng?: number;
    event_time: string;
    private_details: Record<string, string>;
    gemini_analysis: Record<string, unknown>;
  }) {
    return apiFetch<{
      report: ReportItem;
      matches: MatchSummary[];
      agent_timeline: AgentStep[];
      duplicate_warning?: string | null;
    }>("/api/reports", {
      method: "POST",
      body: JSON.stringify(payload),
    });
  },

  deleteReport(reportId: string) {
    return apiFetch<{ deleted: boolean; id: string }>(`/api/reports/${reportId}`, {
      method: "DELETE",
    });
  },

  updateReport(
    reportId: string,
    payload: {
      category?: string;
      colour?: string;
      brand?: string;
      ocr_text?: string;
      description?: string;
      zone?: string;
    }
  ) {
    return apiFetch<ReportItem>(`/api/reports/${reportId}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    });
  },

  claimFoundItem(foundReportId: string) {
    return apiFetch<MatchSummary>(`/api/matches/claim/${foundReportId}`, {
      method: "POST",
    });
  },

  listMatchNotes(matchId: string) {
    return apiFetch<MatchNote[]>(`/api/matches/${matchId}/notes`);
  },

  addMatchNote(matchId: string, message: string) {
    return apiFetch<MatchNote>(`/api/matches/${matchId}/notes`, {
      method: "POST",
      body: JSON.stringify({ message }),
    });
  },

  listMatches(scope: "relevant" | "all" = "relevant") {
    return apiFetch<MatchSummary[]>(`/api/matches?scope=${scope}`);
  },

  getMatchDetail(id: string) {
    return apiFetch<MatchDetail>(`/api/matches/${id}`);
  },

  getVerificationQuiz(matchId: string) {
    return apiFetch<VerificationStart>(`/api/verification/${matchId}`);
  },

  submitVerification(matchId: string, answers: Array<{ index: number; answer: string }>) {
    return apiFetch<VerificationResult>(`/api/verification/${matchId}/submit`, {
      method: "POST",
      body: JSON.stringify({ answers }),
    });
  },

  getHandoverStatus(token: string) {
    return apiFetch<HandoverStatus>(`/api/handover/${encodeURIComponent(token)}`);
  },

  getAdminOverview() {
    return apiFetch<AdminOverview>("/api/admin/overview");
  },

  adminScanToken(token: string) {
    return apiFetch<{
      success: boolean;
      message: string;
      match_id: string;
      status: string;
      desk: string;
      scanned_at: string;
    }>("/api/admin/scan", {
      method: "POST",
      body: JSON.stringify({ token }),
    });
  },

  adminResetDemo() {
    return apiFetch<{
      reset: boolean;
      message: string;
      reset_by: string;
    }>("/api/admin/reset-demo", {
      method: "POST",
    });
  },

  adminClearDemo() {
    return apiFetch<{
      cleared: boolean;
      message: string;
      cleared_by: string;
    }>("/api/admin/clear-demo", {
      method: "POST",
    });
  },

  listNotifications() {
    return apiFetch<NotificationItem[]>("/api/notifications");
  },

  markNotificationRead(id: string) {
    return apiFetch<NotificationItem>(`/api/notifications/${id}/read`, {
      method: "POST",
    });
  },

  getAiStatus() {
    return apiFetch<AIStatus>("/api/ai/status");
  },

  verifyGeminiKey() {
    return apiFetch<{
      connected: boolean;
      model?: string | null;
      latency_ms: number;
      error?: string | null;
      masked_key: string;
    }>("/api/ai/verify", {
      method: "POST",
    });
  },

  configureGeminiKey(apiKey: string, persistToEnv = true) {
    return apiFetch<{
      connected: boolean;
      model?: string | null;
      latency_ms: number;
      masked_key: string;
      persisted_to_env: boolean;
    }>("/api/ai/configure", {
      method: "POST",
      body: JSON.stringify({ api_key: apiKey, persist_to_env: persistToEnv }),
    });
  },

  detectiveChat(message: string) {
    return apiFetch<{
      reply: string;
      source: string;
      live: boolean;
    }>("/api/ai/chat", {
      method: "POST",
      body: JSON.stringify({ message }),
    });
  },

  semanticSearch(q: string) {
    return apiFetch<SemanticSearchResult[]>(
      `/api/ai/semantic-search?q=${encodeURIComponent(q)}`
    );
  },

  suggestClues(category: string, description: string) {
    return apiFetch<{
      inner_zip_item: string;
      sticker: string;
      keychain: string;
      tips?: string[];
      source?: string;
    }>("/api/ai/suggest-clues", {
      method: "POST",
      body: JSON.stringify({ category, description }),
    });
  },
};
