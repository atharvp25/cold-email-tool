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

