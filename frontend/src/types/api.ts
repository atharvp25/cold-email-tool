export interface HealthResponse {
  status: string;
  appName: string;
  mongoConnected: boolean;
  mongoDetail: string;
  databaseName: string;
  demoMode: boolean;
  testEmail: string;
  llmProvider: string;
  llmModel: string;
  dailySendCap: number;
  startupCount: number;
  founderCount: number;
  indexes: Record<string, string[]>;
}

export interface LoginResponse {
  authenticated: boolean;
  token: string;
  userName: string;
  userEmail: string;
  demoMode: boolean;
  testEmail: string;
  dailySendCap: number;
}

export type FactSource = "resume" | "answers" | "user_added";

export interface FactItem {
  id: string;
  text: string;
  source: FactSource;
  removed: boolean;
}

export interface ResumeFacts {
  education: FactItem[];
  experience: FactItem[];
  projects: FactItem[];
  skills: FactItem[];
  awards: FactItem[];
  interests: FactItem[];
}

export interface AnswerFacts {
  targetRoles: FactItem[];
  sectors: FactItem[];
  cities: FactItem[];
  stagePref: FactItem | null;
  hobbies: FactItem[];
  hometown: FactItem | null;
  outsideCollege: FactItem[];
}

export interface ProfileResponse {
  exists: boolean;
  resumeFilename: string | null;
  hasResumeText: boolean;
  extractionMethod: "llm" | "heuristic" | "manual" | null;
  extractionWarning: string | null;
  confirmed: boolean;
  confirmedAt: string | null;
  fromResume: ResumeFacts;
  fromAnswers: AnswerFacts;
  availableSamples: string[];
  activeFactCount: number;
}

export interface QuestionnaireInput {
  targetRoles: string[];
  sectors: string[];
  cities: string[];
  stagePref: string | null;
  hobbies: string[];
  hometown: string | null;
  outsideCollege: string[];
}

export type ConnectionKind =
  | "shared_college"
  | "shared_company"
  | "same_city"
  | "hometown"
  | "sector_fit"
  | "stack_fit"
  | "hiring_signal";

export interface ScoreBreakdownItem {
  key: string;
  label: string;
  points: number;
  maxPoints: number;
  reason: string;
}

export interface ConnectionBadgeItem {
  kind: ConnectionKind;
  label: string;
  factId: string | null;
}

export interface EmailBadgeSummary {
  address: string | null;
  status: string;
  method: string | null;
  emailType: string | null;
  usable: boolean;
}

export interface RankedPersonRow {
  rank: number;
  personId: string;
  name: string;
  role: string;
  startupId: string;
  startupName: string;
  startupDomain: string;
  startupWebsite: string;
  sector: string[];
  city: string;
  stage: string;
  teamSize: number | null;
  hiringSignal: string | null;
  doNotContact: boolean;
  sendable: boolean;
  trackerStage: string | null;
  email: EmailBadgeSummary;
  topSharedConnection: ConnectionBadgeItem | null;
  extraConnectionCount: number;
  connections: ConnectionBadgeItem[];
  score: number;
  reason: string;
  breakdown: ScoreBreakdownItem[];
}

export interface PeopleFilterOptions {
  sectors: string[];
  cities: string[];
  stages: string[];
}

export interface PeopleListResponse {
  profileConfirmed: boolean;
  totalFounders: number;
  sendableCount: number;
  filteredCount: number;
  filterOptions: PeopleFilterOptions;
  items: RankedPersonRow[];
}

export interface NoteItemResponse {
  id: string;
  personId: string;
  text: string;
  at: string;
  reminderAt: string | null;
}

export interface DraftBriefItem {
  id: string;
  subject: string;
  status: string;
  template: string;
  tone: string;
  regenCount: number;
  updatedAt: string;
}

export interface PersonDetailResponse {
  row: RankedPersonRow;
  startupDescription: string;
  whyIWouldJoin: string;
  founderEducation: string[];
  founderPastCompanies: string[];
  startupSourceUrl: string;
  startupSourceName: string;
  founderSourceUrl: string;
  collectedAt: string;
  emailCandidates: EmailBadgeSummary[];
  notes: NoteItemResponse[];
  drafts: DraftBriefItem[];
}

export interface PeopleQueryFilters {
  sector?: string;
  city?: string;
  stage?: string;
  minScore?: number;
  emailStatus?: string;
  connectionType?: string;
  sendableOnly?: boolean;
  q?: string;
}

export type DraftTone = "professional" | "warm" | "concise" | "ambitious";
export type DraftTemplate =
  | "initial_outreach"
  | "follow_up"
  | "thank_you_after_call"
  | "meeting_request"
  | "referral_request";

export type DraftStatus =
  | "draft"
  | "approved"
  | "sent"
  | "failed"
  | "replied"
  | "call_booked"
  | "chat_done"
  | "not_interested"
  | "archived";

export interface AllowedFact {
  id: string;
  owner: "student" | "founder" | "startup";
  category: string;
  text: string;
  source: string;
}

export interface DraftRevision {
  at: string;
  reason: string;
  subject: string;
  body: string;
  usedFactIds: string[];
}

export interface DraftDetailResponse {
  id: string;
  personId: string;
  founderName: string;
  founderRole: string;
  startupName: string;
  startupDomain: string;
  startupCity: string;
  intendedEmail: string | null;
  emailStatus: string;
  subject: string;
  body: string;
  cta: string;
  wordCount: number;
  usedFactIds: string[];
  usedFacts: AllowedFact[];
  allowedFacts: AllowedFact[];
  sharedConnection: string;
  sharedConnectionFactId: string | null;
  generationMethod: "llm" | "template_fallback";
  tone: DraftTone;
  template: DraftTemplate;
  status: DraftStatus;
  regenCount: number;
  resumeAttached: boolean;
  resumeFilename: string | null;
  validationPassed: boolean;
  validationIssues: string[];
  gmailComposeUrl: string;
  mailtoUrl: string;
  demoRecipient: string;
  demoMode: boolean;
  sentAt: string | null;
  deliveredTo: string | null;
  updatedAt: string;
  history: DraftRevision[];
}

export interface DraftsListResponse {
  demoMode: boolean;
  testEmail: string;
  dailySendCap: number;
  sentToday: number;
  items: DraftDetailResponse[];
}

export interface BulkGenerateResponse {
  generatedCount: number;
  skippedCount: number;
  skippedReasons: string[];
  drafts: DraftDetailResponse[];
}

export interface SendDraftResponse {
  draft: DraftDetailResponse;
  deliveryMethod: "smtp" | "compose_fallback";
  actualRecipient: string;
  intendedRecipient: string;
  demoMode: boolean;
  bannerNote: string;
  gmailComposeUrl: string;
  mailtoUrl: string;
  sentToday: number;
  dailySendCap: number;
  smtpError: string | null;
}

export type TrackerStage =
  | "new"
  | "drafted"
  | "approved"
  | "sent"
  | "replied"
  | "call_booked"
  | "chat_done"
  | "not_interested"
  | "archived";

export interface TrackerCardItem {
  personId: string;
  founderName: string;
  founderRole: string;
  startupName: string;
  startupDomain: string;
  startupCity: string;
  stage: TrackerStage;
  draftId: string | null;
  draftSubject: string | null;
  sharedConnection: string;
  emailAddress: string | null;
  emailStatus: string;
  latestNote: string | null;
  nextReminderAt: string | null;
  reminderOverdue: boolean;
  eventCount: number;
  sentAt: string | null;
  repliedAt: string | null;
  updatedAt: string;
}

export interface TrackerListResponse {
  stages: TrackerStage[];
  totalTracked: number;
  dueRemindersCount: number;
  items: TrackerCardItem[];
}

export interface AuditEventItem {
  id: string;
  draftId: string | null;
  personId: string | null;
  type: string;
  at: string;
  detail: Record<string, unknown>;
}

export interface ConnectionPerformanceItem {
  connectionType: string;
  sent: number;
  replied: number;
  replyRatePct: number;
}

export interface AnalyticsSummaryResponse {
  totalTracked: number;
  draftedCount: number;
  approvedCount: number;
  sentCount: number;
  repliedCount: number;
  callBookedCount: number;
  replyRatePct: number;
  dueRemindersCount: number;
  bestConnectionType: string | null;
  stageCounts: Record<string, number>;
  connectionPerformance: ConnectionPerformanceItem[];
}
