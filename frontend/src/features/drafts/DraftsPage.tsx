import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function DraftsPage() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Outreach Drafts</h1>
        <p className="text-sm text-slate-600">
          Fact-validated outreach drafts, highlight inspector, approval gate, and demo-safe mailer wire up in Phase 5.
        </p>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Explicit Approval Required</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-slate-600">
          No draft can be sent until approved, and every send in DEMO_MODE redirects to TEST_EMAIL.
        </CardContent>
      </Card>
    </div>
  );
}

