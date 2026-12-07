import {
  FileText,
  Kanban,
  Lock,
  SlidersHorizontal,
  UserCheck,
  Users,
  X,
} from "lucide-react";
import { Link, NavLink } from "react-router-dom";
import { clearStoredToken } from "@/api/client";
import { LogoMark } from "@/components/layout/LogoMark";
import { cn } from "@/lib/utils";

const NAV_ITEMS = [
  { to: "/people", label: "People", icon: Users },
  { to: "/drafts", label: "Drafts", icon: FileText },
  { to: "/tracker", label: "Tracker", icon: Kanban },
  { to: "/profile", label: "Profile", icon: UserCheck },
  { to: "/settings", label: "Settings", icon: SlidersHorizontal },
] as const;

interface SidebarProps {
  startupCount?: number;
  mobileOpen?: boolean;
  onCloseMobile?: () => void;
}

export function Sidebar({
  startupCount = 0,
  mobileOpen = false,
  onCloseMobile,
}: SidebarProps) {
  const navContent = (
    <div className="flex h-full w-60 flex-col border-r border-slate-200 bg-white">
      <div className="flex h-16 items-center justify-between border-b border-slate-100 px-5">
        <Link
          to="/"
          onClick={onCloseMobile}
          className="flex items-center gap-2.5 focus:outline-none focus-visible:ring-2 focus-visible:ring-teal-700 rounded-lg"
        >
          <LogoMark className="h-8 w-8" />
          <div>
            <div className="text-sm font-semibold tracking-tight text-slate-900">
              FirstNote
            </div>
            <div className="text-[11px] text-slate-500">India Startup Outreach</div>
          </div>
        </Link>
        {onCloseMobile && (
          <button
            type="button"
            onClick={onCloseMobile}
            aria-label="Close navigation menu"
            className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700 md:hidden cursor-pointer"
          >
            <X className="h-4 w-4" />
          </button>
        )}
      </div>

      <nav className="flex-1 space-y-1 p-3" aria-label="Main navigation">
        {NAV_ITEMS.map(({ to, label, icon: Icon }) => (
          <NavLink
            key={to}
            to={to}
            onClick={onCloseMobile}
            className={({ isActive }) =>
              cn(
                "flex items-center gap-3 rounded-lg px-3 py-2 text-sm font-medium transition-colors focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-teal-700",
                isActive
                  ? "bg-teal-50 text-teal-800"
                  : "text-slate-600 hover:bg-slate-100 hover:text-slate-900"
              )
            }
          >
            <Icon className="h-4 w-4 shrink-0" />
            <span>{label}</span>
          </NavLink>
        ))}
      </nav>

      <div className="space-y-2 border-t border-slate-100 p-4">
        <div className="rounded-xl bg-slate-50 p-3 text-xs text-slate-600">
          <div className="font-medium text-slate-800">Verified India DB</div>
          <p className="mt-1 leading-relaxed">
            {startupCount > 0
              ? `${startupCount} public-sourced startups indexed (YC & Stellaris VP).`
              : "Connecting to startup index..."}
          </p>
        </div>
        <button
          type="button"
          onClick={() => {
            clearStoredToken();
            window.dispatchEvent(new CustomEvent("firstnote:unauthorized"));
          }}
          className="flex w-full items-center justify-center gap-1.5 rounded-lg border border-slate-200 px-3 py-1.5 text-xs font-medium text-slate-600 hover:bg-slate-50 hover:text-slate-900 cursor-pointer"
        >
          <Lock className="h-3.5 w-3.5" />
          Lock Workspace
        </button>
      </div>
    </div>
  );

  return (
    <>
      <aside className="hidden shrink-0 md:flex">{navContent}</aside>
      {mobileOpen && (
        <div className="fixed inset-0 z-50 flex md:hidden">
          <div
            className="fixed inset-0 bg-slate-900/40"
            onClick={onCloseMobile}
            aria-hidden="true"
          />
          <div className="relative z-10 flex">{navContent}</div>
        </div>
      )}
    </>
  );
}
