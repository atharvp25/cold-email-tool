import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function TrackerPage() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Outreach Tracker</h1>
        <p className="text-sm text-slate-600">
          9-stage kanban pipeline, notes, follow-up reminders, audit trail, and reply analytics wire up in Phase 6.
        </p>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Pipeline Stages</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-slate-600">
          New · Drafted · Approved · Sent · Replied · Call booked · Chat done · Not interested · Archived
        </CardContent>
      </Card>
    </div>
  );
}

