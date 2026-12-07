import { useState } from "react";
import { Outlet } from "react-router-dom";
import { PasswordGate } from "@/components/layout/PasswordGate";
import { Sidebar } from "@/components/layout/Sidebar";
import { TopBar } from "@/components/layout/TopBar";
import { useHealth } from "@/hooks/useHealth";

export interface AppShellContext {
  searchQuery: string;
  setSearchQuery: (q: string) => void;
}

export function AppShell() {
  const [searchQuery, setSearchQuery] = useState("");
  const [mobileMenuOpen, setMobileMenuOpen] = useState(false);
  const { data: health, isLoading } = useHealth();

  return (
    <PasswordGate>
      <div className="flex min-h-screen bg-slate-50 text-slate-900">
        <Sidebar
          startupCount={health?.startupCount ?? 0}
          mobileOpen={mobileMenuOpen}
          onCloseMobile={() => setMobileMenuOpen(false)}
        />
        <div className="flex min-w-0 flex-1 flex-col">
          <TopBar
            health={health}
            isLoading={isLoading}
            searchQuery={searchQuery}
            onSearchChange={setSearchQuery}
            onOpenMobileMenu={() => setMobileMenuOpen(true)}
          />
          <main className="flex-1 p-4 sm:p-6">
            <Outlet context={{ searchQuery, setSearchQuery } satisfies AppShellContext} />
          </main>
        </div>
      </div>
    </PasswordGate>
  );
}
