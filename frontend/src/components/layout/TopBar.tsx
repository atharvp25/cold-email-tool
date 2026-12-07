import { Menu, Search } from "lucide-react";
import { DemoModeBadge } from "@/components/badges/DemoModeBadge";
import { Input } from "@/components/ui/input";
import type { HealthResponse } from "@/types/api";

interface TopBarProps {
  health?: HealthResponse;
  isLoading: boolean;
  searchQuery: string;
  onSearchChange: (q: string) => void;
  onOpenMobileMenu?: () => void;
}

export function TopBar({
  health,
  isLoading,
  searchQuery,
  onSearchChange,
  onOpenMobileMenu,
}: TopBarProps) {
  return (
    <header className="flex h-16 shrink-0 items-center justify-between gap-3 border-b border-slate-200 bg-white px-4 sm:px-6">
      <div className="flex min-w-0 flex-1 items-center gap-3">
        {onOpenMobileMenu && (
          <button
            type="button"
            onClick={onOpenMobileMenu}
            aria-label="Open navigation menu"
            className="rounded-lg border border-slate-200 p-2 text-slate-600 hover:bg-slate-50 md:hidden cursor-pointer"
          >
            <Menu className="h-4 w-4" />
          </button>
        )}
        <div className="relative w-full max-w-md">
          <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
          <Input
            type="search"
            value={searchQuery}
            onChange={(e) => onSearchChange(e.target.value)}
            placeholder="Search founders, startups, cities, or IIT/BITS/skills..."
            aria-label="Global founder and startup search"
            className="pl-9"
          />
        </div>
      </div>

      <div className="flex shrink-0 items-center gap-3">
        {isLoading ? (
          <span className="text-xs text-slate-500">
            Waking backend (Render free tier cold-start safe)...
          </span>
        ) : health ? (
          <>
            <span className="hidden text-xs text-slate-500 lg:inline">
              LLM:{" "}
              <strong className="font-medium text-slate-700">
                {health.llmProvider}
              </strong>
            </span>
            <DemoModeBadge
              demoMode={health.demoMode}
              testEmail={health.testEmail}
            />
          </>
        ) : (
          <span className="text-xs text-rose-600">Backend offline</span>
        )}
      </div>
    </header>
  );
}
