import { cn } from "@/lib/utils";
import type { EmailBadgeSummary } from "@/types/api";

export function formatEmailBadgeLabel(email: EmailBadgeSummary): string {
  if (email.status === "public") {
    if (email.emailType === "founder_personal") return "Public · Founder";
    if (email.emailType === "team_personal") return "Public · Team";
    return "Public · Inbox";
  }
  if (email.status === "smtp_verified") return "SMTP Checked";
  if (email.status === "guessed_mx_ok") return "Pattern Guess · MX OK";
  if (email.status === "catch_all") return "Pattern Guess · Catch-all";
  if (email.status === "invalid") return "Invalid";
  if (email.status === "unknown") return "Guess · Unchecked";
  return "No Public Email";
}

export function EmailStatusBadge({ email }: { email: EmailBadgeSummary }) {
  const label = formatEmailBadgeLabel(email);
  const style =
    email.status === "public"
      ? "border-emerald-200 bg-emerald-50 text-emerald-800"
      : email.status === "smtp_verified" || email.status === "guessed_mx_ok"
        ? "border-sky-200 bg-sky-50 text-sky-800"
        : email.status === "catch_all"
          ? "border-amber-200 bg-amber-50 text-amber-900"
          : "border-slate-200 bg-slate-100 text-slate-500";

  return (
    <span
      title={email.address || "Run Phase 4 email finder for MX pattern candidates"}
      className={cn(
        "inline-flex items-center rounded-full border px-2 py-0.5 text-[11px] font-medium whitespace-nowrap",
        style
      )}
    >
      {label}
    </span>
  );
}
