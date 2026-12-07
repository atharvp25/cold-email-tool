import { KeyRound, ShieldCheck } from "lucide-react";
import { useEffect, useState } from "react";
import {
  apiClient,
  clearStoredToken,
  getStoredToken,
  setStoredToken,
} from "@/api/client";
import { LogoMark } from "@/components/layout/LogoMark";
import { Button } from "@/components/ui/button";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { Input } from "@/components/ui/input";

interface PasswordGateProps {
  children: React.ReactNode;
}

export function PasswordGate({ children }: PasswordGateProps) {
  const [status, setStatus] = useState<"checking" | "locked" | "unlocked">(
    () => (getStoredToken() ? "checking" : "locked")
  );
  const [password, setPassword] = useState("");
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  useEffect(() => {
    const onUnauthorized = () => {
      clearStoredToken();
      setStatus("locked");
    };
    window.addEventListener("firstnote:unauthorized", onUnauthorized);
    return () =>
      window.removeEventListener("firstnote:unauthorized", onUnauthorized);
  }, []);

  useEffect(() => {
    if (status !== "checking") return;
    apiClient
      .getSession()
      .then(() => setStatus("unlocked"))
      .catch(() => {
        clearStoredToken();
        setStatus("locked");
      });
  }, [status]);

  const handleUnlock = async (e: React.FormEvent) => {
    e.preventDefault();
    setError(null);
    setSubmitting(true);
    try {
      const res = await apiClient.login(password);
      setStoredToken(res.token);
      setPassword("");
      setStatus("unlocked");
    } catch (err) {
      setError(err instanceof Error ? err.message : "Incorrect password.");
    } finally {
      setSubmitting(false);
    }
  };

  if (status === "unlocked") {
    return <>{children}</>;
  }

  if (status === "checking") {
    return (
      <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
        <div className="text-sm text-slate-500">Verifying workspace session...</div>
      </div>
    );
  }

  return (
    <div className="flex min-h-screen items-center justify-center bg-slate-50 p-6">
      <Card className="w-full max-w-md shadow-sm">
        <CardHeader className="space-y-3 border-b border-slate-100 pb-5">
          <div className="flex items-center gap-3">
            <LogoMark className="h-9 w-9" />
            <div>
              <CardTitle>Unlock FirstNote Workspace</CardTitle>
              <p className="mt-1 text-xs text-slate-500">
                Protected by shared `APP_PASSWORD` — single demo student access
              </p>
            </div>
          </div>
        </CardHeader>

        <CardContent className="space-y-4 pt-5">
          <form onSubmit={handleUnlock} className="space-y-3">
            <div>
              <label
                htmlFor="workspace-password"
                className="block text-xs font-medium text-slate-700"
              >
                App Password
              </label>
              <div className="relative mt-1">
                <KeyRound className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
                <Input
                  id="workspace-password"
                  type="password"
                  autoFocus
                  value={password}
                  onChange={(e) => setPassword(e.target.value)}
                  placeholder="Enter shared APP_PASSWORD"
                  className="pl-9"
                />
              </div>
            </div>

            {error && (
              <p role="alert" className="text-xs font-medium text-rose-600">
                {error}
              </p>
            )}

            <Button
              type="submit"
              className="w-full"
              disabled={submitting || !password.trim()}
            >
              {submitting ? "Unlocking..." : "Enter Workspace"}
            </Button>
          </form>

          <div className="flex items-start gap-2 rounded-lg border border-amber-200 bg-amber-50/80 p-3 text-xs text-amber-900">
            <ShieldCheck className="mt-0.5 h-4 w-4 shrink-0 text-amber-700" />
            <span>
              All `/api/*` endpoints require a verified token. Default local password:{" "}
              <code className="rounded bg-amber-100 px-1 py-0.5 font-mono">
                firstnote-demo
              </code>
              .
            </span>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}

