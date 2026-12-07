import { CheckCircle2, Database, KeyRound, ShieldCheck } from "lucide-react";
import { useState } from "react";
import { apiClient, getStoredToken, setStoredToken } from "@/api/client";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { useHealth } from "@/hooks/useHealth";

export function SettingsPage() {
  const { data: health, isLoading } = useHealth();
  const [password, setPassword] = useState("");
  const [authStatus, setAuthStatus] = useState<string | null>(
    getStoredToken() ? "Session token stored locally." : null
  );
  const [authError, setAuthError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  const handleLogin = async (e: React.FormEvent) => {
    e.preventDefault();
    setAuthError(null);
    setSubmitting(true);
    try {
      const res = await apiClient.login(password);
      setStoredToken(res.token);
      setPassword("");
      setAuthStatus(`Authenticated as ${res.userName} (${res.userEmail}).`);
    } catch (err) {
      setAuthError(err instanceof Error ? err.message : "Authentication failed.");
    } finally {
      setSubmitting(false);
    }
  };

  return (
    <div className="mx-auto max-w-4xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">
          System, Safety &amp; Database Diagnostics
        </h1>
        <p className="text-sm text-slate-600">
          Inspect live backend health, MongoDB collection indexes, active LLM fallback,
          and backend-enforced DEMO_MODE protection.
        </p>
      </div>

      {/* Runtime Health */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <ShieldCheck className="h-4 w-4 text-teal-700" />
            Runtime Health (`/api/health`)
          </CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <div className="h-24 animate-pulse rounded-lg bg-slate-100" />
          ) : health ? (
            <dl className="grid grid-cols-1 gap-4 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-xs text-slate-500">MongoDB Connection</dt>
                <dd className="mt-1 font-medium">
                  <Badge variant={health.mongoConnected ? "emerald" : "amber"}>
                    {health.mongoConnected
                      ? `Connected · ${health.databaseName}`
                      : "Offline"}
                  </Badge>
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Demo Safety Guard</dt>
                <dd className="mt-1 font-medium text-slate-900">
                  {health.demoMode
                    ? `Enforced -> ${health.testEmail}`
                    : "Live SMTP enabled"}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Unified LLM Interface</dt>
                <dd className="mt-1 font-medium text-slate-900">
                  {health.llmProvider} · <code className="text-xs">{health.llmModel}</code>
                </dd>
              </div>
              <div>
                <dt className="text-xs text-slate-500">Seeded Dataset &amp; Daily Cap</dt>
                <dd className="mt-1 font-medium text-slate-900">
                  {health.startupCount} startups · {health.founderCount} founders · cap{" "}
                  {health.dailySendCap}/day
                </dd>
              </div>
            </dl>
          ) : (
            <p className="text-sm text-rose-600">
              Could not reach `/api/health`. If running on Render free tier, allow ~30s for
              cold-start wakeup.
            </p>
          )}
        </CardContent>
      </Card>

      {/* Single-User Shared Password Gate */}
      <Card>
        <CardHeader>
          <CardTitle className="flex items-center gap-2">
            <KeyRound className="h-4 w-4 text-teal-700" />
            Shared App Password Access
          </CardTitle>
        </CardHeader>
        <CardContent className="space-y-3">
          <p className="text-xs text-slate-600">
            Single demo student access controlled by `APP_PASSWORD` in `.env` (no OAuth,
            signup, or billing).
          </p>
          <form onSubmit={handleLogin} className="flex max-w-md items-center gap-2">
            <Input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Enter APP_PASSWORD (default: firstnote-demo)"
              aria-label="Shared app password"
            />
            <Button type="submit" size="sm" disabled={submitting || !password}>
              {submitting ? "Verifying..." : "Verify"}
            </Button>
          </form>
          {authStatus && (
            <p className="flex items-center gap-1.5 text-xs font-medium text-emerald-700">
              <CheckCircle2 className="h-3.5 w-3.5" />
              {authStatus}
            </p>
          )}
          {authError && <p className="text-xs text-rose-600">{authError}</p>}
        </CardContent>
      </Card>

      {/* MongoDB Indexes Table */}
      {health && Object.keys(health.indexes).length > 0 && (
        <Card>
          <CardHeader>
            <CardTitle className="flex items-center gap-2">
              <Database className="h-4 w-4 text-teal-700" />
              MongoDB Collections &amp; Indexes ({Object.keys(health.indexes).length})
            </CardTitle>
          </CardHeader>
          <CardContent>
            <div className="divide-y divide-slate-100 text-xs">
              {Object.entries(health.indexes).map(([coll, idxNames]) => (
                <div
                  key={coll}
                  className="flex flex-wrap items-center justify-between gap-2 py-2.5"
                >
                  <code className="font-semibold text-slate-900">{coll}</code>
                  <div className="flex flex-wrap gap-1.5">
                    {idxNames.map((name) => (
                      <Badge key={name} variant="neutral" className="font-mono text-[10px]">
                        {name}
                      </Badge>
                    ))}
                  </div>
                </div>
              ))}
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
