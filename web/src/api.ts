import type {
  BirthInput,
  BlindTestResultResponse,
  BlindTestStartResponse,
  BlindVerdict,
  ChartResponse,
  ChatQuota,
  ChatReplyResponse,
  ChatStatusResponse,
  ClaimCard,
  EvidenceResponse,
  MatchResponse,
  PlaceOption,
  SessionHistoryResponse,
  Verdict,
  WhatIfResponse,
} from "./types";

// In Capacitor Android or custom deployments, set VITE_API_BASE to your Cloud Run URL
const API_BASE = (import.meta.env.VITE_API_BASE as string | undefined)?.replace(/\/$/, "") || "";

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  const res = await fetch(`${API_BASE}${path}`, {
    headers: { "Content-Type": "application/json", ...(init?.headers || {}) },
    ...init,
  });
  if (!res.ok) {
    const body = await res.json().catch(() => ({}));
    throw new Error(body.detail || `Request failed (${res.status})`);
  }
  return res.json();
}

export function getOrCreateSessionId(): string {
  const key = "jadhagam_lab_session_id";
  let sid = localStorage.getItem(key);
  if (!sid) {
    sid = crypto.randomUUID ? crypto.randomUUID() : `sess_${Date.now()}_${Math.random().toString(36).slice(2)}`;
    localStorage.setItem(key, sid);
  }
  return sid;
}

export function setSessionId(sessionId: string): void {
  localStorage.setItem("jadhagam_lab_session_id", sessionId);
}

export function createFreshSessionId(): string {
  const sid = crypto.randomUUID ? crypto.randomUUID() : `sess_${Date.now()}_${Math.random().toString(36).slice(2)}`;
  localStorage.setItem("jadhagam_lab_session_id", sid);
  return sid;
}

export async function fetchSessionHistory(sessionId?: string): Promise<SessionHistoryResponse> {
  const sid = sessionId || getOrCreateSessionId();
  return request<SessionHistoryResponse>(`/api/session/${encodeURIComponent(sid)}`);
}

export async function updateSessionHandle(display_handle: string): Promise<{ session_id: string; sync_code: string; display_handle: string }> {
  return request("/api/session/handle", {
    method: "POST",
    body: JSON.stringify({ session_id: getOrCreateSessionId(), display_handle }),
  });
}

export async function restoreSessionByCode(sync_code: string): Promise<SessionHistoryResponse> {
  return request<SessionHistoryResponse>("/api/session/restore", {
    method: "POST",
    body: JSON.stringify({ sync_code }),
  });
}

export async function searchPlaces(q: string): Promise<PlaceOption[]> {
  const data = await request<{ places: PlaceOption[] }>(`/api/places?q=${encodeURIComponent(q)}&limit=12`);
  return data.places;
}

export async function fetchChart(birth: BirthInput): Promise<ChartResponse> {
  return request<ChartResponse>("/api/chart", {
    method: "POST",
    body: JSON.stringify({ ...birth, session_id: getOrCreateSessionId() }),
  });
}

export async function fetchWhatIf(
  birth: BirthInput,
  shift: {
    time_delta_minutes: number;
    date_delta_days: number;
    alt_place?: string;
    alt_lat?: number;
    alt_lon?: number;
    alt_tz?: number;
  }
): Promise<WhatIfResponse> {
  return request<WhatIfResponse>("/api/what-if", {
    method: "POST",
    body: JSON.stringify({ ...birth, ...shift, session_id: getOrCreateSessionId() }),
  });
}

export async function startBlindTest(birth: BirthInput): Promise<BlindTestStartResponse> {
  return request<BlindTestStartResponse>("/api/blind-test/start", {
    method: "POST",
    body: JSON.stringify({ ...birth, session_id: getOrCreateSessionId() }),
  });
}

export async function submitBlindTest(
  test_id: string,
  answers: { card_id: string; verdict: BlindVerdict }[]
): Promise<BlindTestResultResponse> {
  return request<BlindTestResultResponse>("/api/blind-test/submit", {
    method: "POST",
    body: JSON.stringify({
      test_id,
      session_id: getOrCreateSessionId(),
      answers,
    }),
  });
}

export async function submitClaimFeedback(
  claim: ClaimCard,
  verdict: Verdict,
  opts: { is_real_chart?: boolean; source_mode?: "my_chart" | "what_if" | "blind_test" } = {}
) {
  return request<{ status: string; id: string }>("/api/feedback/claim", {
    method: "POST",
    body: JSON.stringify({
      session_id: getOrCreateSessionId(),
      rule_id: claim.id,
      rule_title: claim.title,
      rule_source: claim.source,
      domain: claim.domain,
      claim_type: claim.claim_type,
      is_real_chart: opts.is_real_chart ?? true,
      source_mode: opts.source_mode ?? "my_chart",
      verdict,
      weight: claim.weight,
      minute_sensitive: claim.minute_sensitive,
    }),
  });
}

export async function submitWhatIfFeedback(payload: {
  shift_type: string;
  time_delta_mins: number;
  date_delta_days: number;
  place_from: string;
  place_to: string;
  lagna_changed: boolean;
  yogas_changed: number;
  claims_changed: number;
  preferred_alternate: "real" | "alternate" | "neither";
}) {
  return request<{ status: string; id: string }>("/api/feedback/what-if", {
    method: "POST",
    body: JSON.stringify({ session_id: getOrCreateSessionId(), ...payload }),
  });
}

export async function fetchMatch(groom: BirthInput, bride: BirthInput): Promise<MatchResponse> {
  return request<MatchResponse>("/api/match", {
    method: "POST",
    body: JSON.stringify({ groom, bride, session_id: getOrCreateSessionId() }),
  });
}

export async function submitMatchFeedback(payload: {
  guna_score: number;
  porutham_score: number;
  dosha_status: string;
  verdict_predicted: string;
  actual_outcome: "thriving" | "mixed" | "strained" | "ended" | "just_exploring";
}) {
  return request<{ status: string; id: string }>("/api/feedback/match", {
    method: "POST",
    body: JSON.stringify({ session_id: getOrCreateSessionId(), ...payload }),
  });
}

export async function fetchEvidence(): Promise<EvidenceResponse> {
  return request<EvidenceResponse>("/api/evidence");
}

export async function synthesizeChart(birth: BirthInput, question: string) {
  return request<{ mode: "live" | "prompt_only"; answer?: string; message?: string; system_prompt: string; user_prompt?: string }>(
    "/api/synthesize",
    {
      method: "POST",
      body: JSON.stringify({ ...birth, question }),
    }
  );
}

export async function fetchChatStatus(): Promise<ChatStatusResponse> {
  return request<ChatStatusResponse>(
    `/api/chat/status?session_id=${encodeURIComponent(getOrCreateSessionId())}`
  );
}

export async function sendChatMessage(
  birth: BirthInput,
  question: string,
  history: { role: "user" | "assistant"; content: string }[]
): Promise<ChatReplyResponse> {
  const res = await fetch(`${API_BASE}/api/chat`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({
      ...birth,
      session_id: getOrCreateSessionId(),
      question,
      history,
    }),
  });
  const body = await res.json().catch(() => ({}));
  if (!res.ok) {
    const detail = body.detail;
    const err = new Error(
      typeof detail === "string" ? detail : detail?.message || `Chat failed (${res.status})`
    ) as Error & { code?: string; quota?: ChatQuota };
    if (detail && typeof detail === "object") {
      err.code = detail.code;
      err.quota = detail.quota;
    }
    throw err;
  }
  return body as ChatReplyResponse;
}

export async function loginAccount(email: string, display_name: string) {
  return request<{
    session_id: string;
    sync_code: string;
    user: { email: string; display_name: string; auth_provider: string };
    quota: ChatQuota;
  }>("/api/auth/login", {
    method: "POST",
    body: JSON.stringify({
      session_id: getOrCreateSessionId(),
      email,
      display_name,
    }),
  });
}
