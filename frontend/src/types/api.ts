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
