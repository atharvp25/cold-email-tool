import { Badge } from "@/components/ui/badge";
import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useHealth } from "@/hooks/useHealth";

export function SettingsPage() {
  const { data: health, isLoading } = useHealth();

  return (
    <div className="max-w-3xl space-y-6">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">System &amp; Safety Status</h1>
        <p className="text-sm text-slate-600">
          Live backend health, MongoDB collection indexes, LLM provider, and DEMO_MODE enforcement.
        </p>
      </div>

      <Card>
        <CardHeader>
          <CardTitle>Runtime Health (`/api/health`)</CardTitle>
        </CardHeader>
        <CardContent>
          {isLoading ? (
            <p className="text-sm text-slate-500">Checking backend health...</p>
          ) : health ? (
            <dl className="grid grid-cols-1 gap-4 text-sm sm:grid-cols-2">
              <div>
                <dt className="text-slate-500">MongoDB</dt>
                <dd className="mt-1 font-medium">
                  <Badge variant={health.mongoConnected ? "emerald" : "amber"}>
                    {health.mongoConnected ? `Connected (${health.databaseName})` : "Offline"}
                  </Badge>
                </dd>
              </div>
              <div>
                <dt className="text-slate-500">Demo Safety Guard</dt>
                <dd className="mt-1 font-medium text-slate-900">
                  {health.demoMode
                    ? `Enforced -> ${health.testEmail}`
                    : "Disabled"}
                </dd>
              </div>
              <div>
                <dt className="text-slate-500">LLM Interface</dt>
                <dd className="mt-1 font-medium text-slate-900">
                  {health.llmProvider} ({health.llmModel})
                </dd>
              </div>
              <div>
                <dt className="text-slate-500">Seeded Dataset</dt>
                <dd className="mt-1 font-medium text-slate-900">
                  {health.startupCount} startups · {health.founderCount} founders
                </dd>
              </div>
            </dl>
          ) : (
            <p className="text-sm text-rose-600">Could not reach `/api/health`.</p>
          )}
        </CardContent>
      </Card>
    </div>
  );
}

