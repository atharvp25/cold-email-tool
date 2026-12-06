import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";
import { useHealth } from "@/hooks/useHealth";

export function PeoplePage() {
  const { data: health } = useHealth();

  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Ranked Founders</h1>
        <p className="text-sm text-slate-600">
          {health?.founderCount ?? 0} founders across {health?.startupCount ?? 0} verified
          Indian startups ready for deterministic matching in Phase 3.
        </p>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Startup &amp; Founder Index Ready</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-slate-600">
          Confirm your CV and background facts in Profile (Phase 2) to unlock the
          100-point deterministic founder ranking table, filters, and side drawer.
        </CardContent>
      </Card>
    </div>
  );
}

