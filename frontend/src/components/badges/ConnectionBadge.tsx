import {
  Briefcase,
  Code2,
  GraduationCap,
  MapPin,
  Sparkles,
  Target,
} from "lucide-react";
import { cn } from "@/lib/utils";
import type { ConnectionBadgeItem, ConnectionKind } from "@/types/api";

const KIND_STYLES: Record<
  ConnectionKind,
  { cls: string; icon: typeof GraduationCap }
> = {
  shared_college: {
    cls: "border-indigo-200 bg-indigo-50 text-indigo-800",
    icon: GraduationCap,
  },
  shared_company: {
    cls: "border-violet-200 bg-violet-50 text-violet-800",
    icon: Briefcase,
  },
  same_city: {
    cls: "border-teal-200 bg-teal-50 text-teal-800",
    icon: MapPin,
  },
  hometown: {
    cls: "border-cyan-200 bg-cyan-50 text-cyan-800",
    icon: MapPin,
  },
  sector_fit: {
    cls: "border-sky-200 bg-sky-50 text-sky-800",
    icon: Target,
  },
  stack_fit: {
    cls: "border-emerald-200 bg-emerald-50 text-emerald-800",
    icon: Code2,
  },
  hiring_signal: {
    cls: "border-amber-200 bg-amber-50 text-amber-900",
    icon: Sparkles,
  },
};

export function ConnectionBadge({
  connection,
  className,
}: {
  connection: ConnectionBadgeItem;
  className?: string;
}) {
  const cfg = KIND_STYLES[connection.kind] ?? KIND_STYLES.sector_fit;
  const Icon = cfg.icon;
  return (
    <span
      className={cn(
        "inline-flex items-center gap-1 rounded-full border px-2.5 py-0.5 text-xs font-medium",
        cfg.cls,
        className
      )}
    >
      <Icon className="h-3 w-3 shrink-0" />
      <span className="truncate">{connection.label}</span>
    </span>
  );
}
