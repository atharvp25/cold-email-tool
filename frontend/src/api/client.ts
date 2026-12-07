import type {
  AnalyticsSummaryResponse,
  AuditEventItem,
  BulkGenerateResponse,
  DraftDetailResponse,
  DraftTemplate,
  DraftTone,
  DraftsListResponse,
  HealthResponse,
  LoginResponse,
  NoteItemResponse,
  PeopleListResponse,
  PeopleQueryFilters,
  PersonDetailResponse,
  ProfileResponse,
  QuestionnaireInput,
  RankedPersonRow,
  SendDraftResponse,
  TrackerCardItem,
  TrackerListResponse,
  TrackerStage,
} from "@/types/api";

// In single-container production builds, leave VITE_API_BASE_URL empty so all requests
// hit relative `/api/*` on the same origin with zero CORS configuration needed.
const API_BASE = (
  import.meta.env.PROD ? import.meta.env.VITE_API_BASE_URL || "" : import.meta.env.VITE_API_BASE_URL || ""
)
  .trim()
  .replace(/\/$/, "");
const TOKEN_KEY = "firstnote_token";

export function getStoredToken(): string {
  return localStorage.getItem(TOKEN_KEY) || "";
}

export function setStoredToken(token: string): void {
  localStorage.setItem(TOKEN_KEY, token);
}

export function clearStoredToken(): void {
  localStorage.removeItem(TOKEN_KEY);
}

async function requestJson<T>(path: string, init?: RequestInit): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(init?.headers);
  if (!headers.has("Content-Type") && !(init?.body instanceof FormData)) {
    headers.set("Content-Type", "application/json");
  }
  if (token) {
    headers.set("X-App-Token", token);
  }

  const res = await fetch(`${API_BASE}${path}`, {
    ...init,
    headers,
  });

  if (!res.ok) {
    if (res.status === 401 && path !== "/api/auth/login") {
      clearStoredToken();
      window.dispatchEvent(new CustomEvent("firstnote:unauthorized"));
    }
    const errBody = await res.json().catch(() => ({ detail: res.statusText }));
    throw new Error(errBody.detail || `Request failed (${res.status})`);
  }
  if (res.status === 204) {
    return undefined as T;
  }
  return res.json() as Promise<T>;
}

function buildQuery(params: Record<string, string | number | boolean | undefined>): string {
  const sp = new URLSearchParams();
  for (const [k, v] of Object.entries(params)) {
    if (v !== undefined && v !== "" && v !== false) {
      sp.set(k, String(v));
    }
  }
  const s = sp.toString();
  return s ? `?${s}` : "";
}

export const apiClient = {
  getHealth: () => requestJson<HealthResponse>("/api/health"),
  login: (password: string) =>
    requestJson<LoginResponse>("/api/auth/login", {
      method: "POST",
      body: JSON.stringify({ password }),
    }),
  getSession: () =>
    requestJson<{ userName: string; userEmail: string; demoMode: boolean }>(
      "/api/auth/session"
    ),

  // Phase 2 — Profile & CV
  getProfile: () => requestJson<ProfileResponse>("/api/profile"),
  uploadResume: (file: File) => {
    const fd = new FormData();
    fd.append("file", file);
    return requestJson<ProfileResponse>("/api/profile/resume", {
      method: "POST",
      body: fd,
    });
  },
  loadSampleResume: (sampleName: string) =>
    requestJson<ProfileResponse>(
      `/api/profile/samples/${encodeURIComponent(sampleName)}`,
      { method: "POST" }
    ),
  saveAnswers: (payload: QuestionnaireInput) =>
    requestJson<ProfileResponse>("/api/profile/answers", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  addFact: (section: "fromResume" | "fromAnswers", category: string, text: string) =>
    requestJson<ProfileResponse>("/api/profile/facts", {
      method: "POST",
      body: JSON.stringify({ section, category, text }),
    }),
  updateFact: (factId: string, patch: { text?: string; removed?: boolean }) =>
    requestJson<ProfileResponse>(`/api/profile/facts/${encodeURIComponent(factId)}`, {
      method: "PATCH",
      body: JSON.stringify(patch),
    }),
  confirmProfile: () =>
    requestJson<ProfileResponse>("/api/profile/confirm", { method: "POST" }),
  deleteProfile: () =>
    requestJson<ProfileResponse>("/api/profile", { method: "DELETE" }),

  // Phase 3 — Ranked Founders & Drawer
  listPeople: (filters: PeopleQueryFilters) =>
    requestJson<PeopleListResponse>(
      `/api/people${buildQuery({
        sector: filters.sector,
        city: filters.city,
        stage: filters.stage,
        minScore: filters.minScore && filters.minScore > 0 ? filters.minScore : undefined,
        emailStatus: filters.emailStatus,
        connectionType: filters.connectionType,
        sendableOnly: filters.sendableOnly,
        q: filters.q,
      })}`
    ),
  getPersonDetail: (personId: string) =>
    requestJson<PersonDetailResponse>(`/api/people/${encodeURIComponent(personId)}`),
  setDoNotContact: (personId: string, doNotContact: boolean) =>
    requestJson<RankedPersonRow>(
      `/api/people/${encodeURIComponent(personId)}/do-not-contact`,
      {
        method: "POST",
        body: JSON.stringify({ doNotContact }),
      }
    ),
  addToTracker: (personId: string, stage = "new") =>
    requestJson<RankedPersonRow>(
      `/api/people/${encodeURIComponent(personId)}/tracker`,
      {
        method: "POST",
        body: JSON.stringify({ stage }),
      }
    ),
  addNote: (personId: string, text: string, reminderAt: string | null) =>
    requestJson<NoteItemResponse>(
      `/api/people/${encodeURIComponent(personId)}/notes`,
      {
        method: "POST",
        body: JSON.stringify({ text, reminderAt }),
      }
    ),
  deleteNote: (noteId: string) =>
    requestJson<void>(`/api/people/notes/${encodeURIComponent(noteId)}`, {
      method: "DELETE",
    }),

  // Phase 5 — Fact-Grounded Drafts & Demo-Safe Mailer
  listDrafts: () => requestJson<DraftsListResponse>("/api/drafts"),
  getDraft: (draftId: string) =>
    requestJson<DraftDetailResponse>(`/api/drafts/${encodeURIComponent(draftId)}`),
  generateDrafts: (payload: {
    personIds: string[];
    template?: DraftTemplate;
    tone?: DraftTone;
    resumeAttached?: boolean;
  }) =>
    requestJson<BulkGenerateResponse>("/api/drafts/generate", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  editDraft: (
    draftId: string,
    payload: { subject?: string; body?: string; resumeAttached?: boolean }
  ) =>
    requestJson<DraftDetailResponse>(`/api/drafts/${encodeURIComponent(draftId)}`, {
      method: "PATCH",
      body: JSON.stringify(payload),
    }),
  regenerateDraft: (
    draftId: string,
    payload: { template?: DraftTemplate; tone?: DraftTone }
  ) =>
    requestJson<DraftDetailResponse>(
      `/api/drafts/${encodeURIComponent(draftId)}/regenerate`,
      {
        method: "POST",
        body: JSON.stringify(payload),
      }
    ),
  approveDraft: (draftId: string) =>
    requestJson<DraftDetailResponse>(
      `/api/drafts/${encodeURIComponent(draftId)}/approve`,
      { method: "POST" }
    ),
  sendDraft: (draftId: string) =>
    requestJson<SendDraftResponse>(
      `/api/drafts/${encodeURIComponent(draftId)}/send`,
      { method: "POST" }
    ),
  markDraftSent: (draftId: string) =>
    requestJson<DraftDetailResponse>(
      `/api/drafts/${encodeURIComponent(draftId)}/mark-sent`,
      { method: "POST" }
    ),

  // Phase 6 — Outreach Tracker, Audit Trail & Analytics-Lite
  getTracker: () => requestJson<TrackerListResponse>("/api/tracker"),
  updateTrackerStage: (personId: string, stage: TrackerStage, note?: string) =>
    requestJson<TrackerCardItem>(
      `/api/tracker/${encodeURIComponent(personId)}/stage`,
      {
        method: "PATCH",
        body: JSON.stringify({ stage, note: note || null }),
      }
    ),
  getPersonEvents: (personId: string) =>
    requestJson<AuditEventItem[]>(
      `/api/tracker/${encodeURIComponent(personId)}/events`
    ),
  getAnalytics: () => requestJson<AnalyticsSummaryResponse>("/api/analytics"),
};
