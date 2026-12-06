import { RotateCcw } from "lucide-react";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import type { PeopleFilterOptions, PeopleQueryFilters } from "@/types/api";

interface PeopleFiltersProps {
  filters: PeopleQueryFilters;
  options: PeopleFilterOptions;
  profileConfirmed: boolean;
  onChange: (next: PeopleQueryFilters) => void;
  onReset: () => void;
}

const CONNECTION_OPTIONS = [
  { value: "", label: "All connection types" },
  { value: "shared_college", label: "Shared college" },
  { value: "shared_company", label: "Shared past company" },
  { value: "same_city", label: "Same city" },
  { value: "hometown", label: "Hometown" },
  { value: "sector_fit", label: "Sector overlap" },
  { value: "stack_fit", label: "Tech stack fit" },
  { value: "hiring_signal", label: "Active hiring signal" },
];

const EMAIL_STATUS_OPTIONS = [
  { value: "", label: "All email states" },
  { value: "usable", label: "Usable emails only" },
  { value: "public", label: "Public on company site" },
  { value: "guessed_mx_ok", label: "Pattern guess · MX OK" },
  { value: "missing", label: "No email yet" },
];

export function countActiveFilters(f: PeopleQueryFilters): number {
  let c = 0;
  if (f.sector) c++;
  if (f.city) c++;
  if (f.stage) c++;
  if (f.minScore && f.minScore > 0) c++;
  if (f.emailStatus) c++;
  if (f.connectionType) c++;
  if (f.sendableOnly) c++;
  return c;
}

export function PeopleFilters({
  filters,
  options,
  profileConfirmed,
  onChange,
  onReset,
}: PeopleFiltersProps) {
  const activeCount = countActiveFilters(filters);

  return (
    <Card className="h-fit space-y-4 p-4">
      <div className="flex items-center justify-between border-b border-slate-100 pb-3">
        <div>
          <h2 className="text-sm font-semibold text-slate-900">Filters</h2>
          <p className="text-[11px] text-slate-500">
            {activeCount > 0 ? `${activeCount} active` : "Showing all founders"}
          </p>
        </div>
        {activeCount > 0 && (
          <Button variant="ghost" size="sm" type="button" onClick={onReset}>
            <RotateCcw className="h-3.5 w-3.5" />
            Reset
          </Button>
        )}
      </div>

      {/* Sendable Only Guard */}
      <label className="flex cursor-pointer items-start gap-2.5 rounded-lg border border-slate-200 bg-slate-50 p-2.5">
        <input
          type="checkbox"
          checked={Boolean(filters.sendableOnly)}
          onChange={(e) =>
            onChange({ ...filters, sendableOnly: e.target.checked })
          }
          className="mt-0.5 h-4 w-4 rounded border-slate-300 accent-teal-700"
        />
        <span className="text-xs leading-snug text-slate-700">
          <strong className="block font-medium text-slate-900">Sendable only</strong>
          Excludes Do-Not-Contact &amp; founders without a usable email
        </span>
      </label>

      {/* Sector */}
      <div>
        <label
          htmlFor="filter-sector"
          className="block text-xs font-medium text-slate-700"
        >
          Sector
        </label>
        <select
          id="filter-sector"
          value={filters.sector ?? ""}
          onChange={(e) => onChange({ ...filters, sector: e.target.value })}
          className="mt-1 flex h-8.5 w-full rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-700"
        >
          <option value="">All sectors</option>
          {options.sectors.map((s) => (
            <option key={s} value={s}>
              {s}
            </option>
          ))}
        </select>
      </div>

      {/* City */}
      <div>
        <label
          htmlFor="filter-city"
          className="block text-xs font-medium text-slate-700"
        >
          City
        </label>
        <select
          id="filter-city"
          value={filters.city ?? ""}
          onChange={(e) => onChange({ ...filters, city: e.target.value })}
          className="mt-1 flex h-8.5 w-full rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-700"
        >
          <option value="">All Indian hubs</option>
          {options.cities.map((c) => (
            <option key={c} value={c}>
              {c}
            </option>
          ))}
        </select>
      </div>

      {/* Stage */}
      <div>
        <label
          htmlFor="filter-stage"
          className="block text-xs font-medium text-slate-700"
        >
          Stage
        </label>
        <select
          id="filter-stage"
          value={filters.stage ?? ""}
          onChange={(e) => onChange({ ...filters, stage: e.target.value })}
          className="mt-1 flex h-8.5 w-full rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-700"
        >
          <option value="">All stages</option>
          {options.stages.map((st) => (
            <option key={st} value={st}>
              {st}
            </option>
          ))}
        </select>
      </div>

      {/* Min Score */}
      <div>
        <div className="flex items-center justify-between text-xs">
          <label htmlFor="filter-score" className="font-medium text-slate-700">
            Min Score
          </label>
          <span className="font-semibold text-teal-700 tabular-nums">
            {filters.minScore ?? 0}+
          </span>
        </div>
        <input
          id="filter-score"
          type="range"
          min={0}
          max={90}
          step={5}
          disabled={!profileConfirmed}
          value={filters.minScore ?? 0}
          onChange={(e) =>
            onChange({ ...filters, minScore: Number(e.target.value) })
          }
          className="mt-1.5 w-full accent-teal-700 disabled:opacity-40"
        />
      </div>

      {/* Email status */}
      <div>
        <label
          htmlFor="filter-email"
          className="block text-xs font-medium text-slate-700"
        >
          Email Status
        </label>
        <select
          id="filter-email"
          value={filters.emailStatus ?? ""}
          onChange={(e) => onChange({ ...filters, emailStatus: e.target.value })}
          className="mt-1 flex h-8.5 w-full rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-700"
        >
          {EMAIL_STATUS_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>

      {/* Connection type */}
      <div>
        <label
          htmlFor="filter-conn"
          className="block text-xs font-medium text-slate-700"
        >
          Connection Type
        </label>
        <select
          id="filter-conn"
          value={filters.connectionType ?? ""}
          disabled={!profileConfirmed}
          onChange={(e) =>
            onChange({ ...filters, connectionType: e.target.value })
          }
          className="mt-1 flex h-8.5 w-full rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-800 focus:outline-none focus:ring-2 focus:ring-teal-700 disabled:opacity-50"
        >
          {CONNECTION_OPTIONS.map((opt) => (
            <option key={opt.value} value={opt.value}>
              {opt.label}
            </option>
          ))}
        </select>
      </div>
    </Card>
  );
}
