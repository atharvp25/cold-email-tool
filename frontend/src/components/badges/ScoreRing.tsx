import { cn } from "@/lib/utils";

export function ScoreRing({
  score,
  confirmed,
}: {
  score: number;
  confirmed: boolean;
}) {
  if (!confirmed) {
    return (
      <span className="inline-flex h-9 w-11 items-center justify-center rounded-lg bg-slate-100 text-xs font-medium text-slate-400">
        —
      </span>
    );
  }

  const clamped = Math.max(0, Math.min(100, score));
  const radius = 14;
  const circumference = 2 * Math.PI * radius;
  const dashOffset = circumference - (clamped / 100) * circumference;

  const tone =
    clamped >= 75
      ? "text-teal-700"
      : clamped >= 50
        ? "text-sky-700"
        : "text-slate-500";

  return (
    <div className="inline-flex items-center gap-1.5" title={`${clamped} / 100 match score`}>
      <svg className="h-9 w-9 -rotate-90" viewBox="0 0 36 36" aria-hidden="true">
        <circle
          cx="18"
          cy="18"
          r={radius}
          fill="none"
          className="stroke-slate-200"
          strokeWidth="3.2"
        />
        <circle
          cx="18"
          cy="18"
          r={radius}
          fill="none"
          stroke="currentColor"
          strokeWidth="3.2"
          strokeDasharray={circumference}
          strokeDashoffset={dashOffset}
          strokeLinecap="round"
          className={cn("transition-all", tone)}
        />
      </svg>
      <span className={cn("text-sm font-semibold tabular-nums", tone)}>{clamped}</span>
    </div>
  );
}
