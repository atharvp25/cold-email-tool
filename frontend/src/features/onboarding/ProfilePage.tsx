import { Card, CardContent, CardHeader, CardTitle } from "@/components/ui/card";

export function ProfilePage() {
  return (
    <div className="space-y-4">
      <div>
        <h1 className="text-xl font-semibold text-slate-900">Your Background</h1>
        <p className="text-sm text-slate-600">
          CV upload (PDF/DOCX), questionnaire, and separated fact review wire up in Phase 2.
        </p>
      </div>
      <Card>
        <CardHeader>
          <CardTitle>Nothing is matched until you confirm</CardTitle>
        </CardHeader>
        <CardContent className="text-sm text-slate-600">
          Facts from your CV and facts from your questionnaire stay separated and
          individually editable.
        </CardContent>
      </Card>
    </div>
  );
}

