import { ShieldCheck } from "lucide-react";
import { Badge } from "@/components/ui/badge";

interface DemoModeBadgeProps {
  demoMode: boolean;
  testEmail: string;
}

export function DemoModeBadge({ demoMode, testEmail }: DemoModeBadgeProps) {
  if (!demoMode) {
    return <Badge variant="neutral">Live SMTP Mode</Badge>;
  }
  return (
    <Badge
      variant="amber"
      title={`Backend DEMO_MODE=true enforces redirection of all sends to ${testEmail}`}
      className="px-3 py-1 font-medium"
    >
      <ShieldCheck className="h-3.5 w-3.5 text-amber-700" />
      <span>Demo Safe · Redirects to {testEmail}</span>
    </Badge>
  );
}

