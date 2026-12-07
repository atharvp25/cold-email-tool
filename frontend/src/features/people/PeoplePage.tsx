import { ArrowUpDown, MailPlus, ShieldAlert, UserCheck, X } from "lucide-react";
import { useEffect, useMemo, useRef, useState } from "react";
import { Link, useNavigate, useOutletContext } from "react-router-dom";
import { apiClient } from "@/api/client";
import { ConnectionBadge } from "@/components/badges/ConnectionBadge";
import { EmailStatusBadge } from "@/components/badges/EmailStatusBadge";
import { ScoreRing } from "@/components/badges/ScoreRing";
import type { AppShellContext } from "@/components/layout/AppShell";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { FounderDrawer } from "@/features/people/FounderDrawer";
import { PeopleFilters } from "@/features/people/PeopleFilters";
import { usePeople } from "@/hooks/usePeople";
import { cn } from "@/lib/utils";
import type {
  DraftTemplate,
  DraftTone,
  PeopleQueryFilters,
  RankedPersonRow,
} from "@/types/api";

export type SortField = "rank" | "score" | "name" | "startup";

export function sortPeopleRows(
  rows: RankedPersonRow[],
  field: SortField,
  asc: boolean
): RankedPersonRow[] {
  const copy = [...rows];
  copy.sort((a, b) => {
    let cmp = 0;
    if (field === "rank") cmp = a.rank - b.rank;
    else if (field === "score") cmp = b.score - a.score;
    else if (field === "name") cmp = a.name.localeCompare(b.name);
    else if (field === "startup") cmp = a.startupName.localeCompare(b.startupName);
    return asc ? cmp : -cmp;
  });
  return copy;
}

export function PeoplePage() {
  const navigate = useNavigate();
  const { searchQuery } = useOutletContext<AppShellContext>();
  const [filters, setFilters] = useState<PeopleQueryFilters>({
    sendableOnly: false,
    minScore: 0,
  });
  const [sortField, setSortField] = useState<SortField>("rank");
  const [sortAsc, setSortAsc] = useState(true);
  const [selectedPersonId, setSelectedPersonId] = useState<string | null>(null);

  // Phase 5 bulk selection + cancellable batch progress state
  const [checkedIds, setCheckedIds] = useState<string[]>([]);
  const [bulkTemplate, setBulkTemplate] = useState<DraftTemplate>("initial_outreach");
  const [bulkTone, setBulkTone] = useState<DraftTone>("warm");
  const [batchProgress, setBatchProgress] = useState<{
    done: number;
    total: number;
    running: boolean;
  } | null>(null);
  const cancelBatchRef = useRef(false);

  const mergedFilters = useMemo(
    () => ({ ...filters, q: searchQuery.trim() || undefined }),
    [filters, searchQuery]
  );

  const { data, isLoading, error } = usePeople(mergedFilters);

  const sortedItems = useMemo(
    () => sortPeopleRows(data?.items ?? [], sortField, sortAsc),
    [data?.items, sortField, sortAsc]
  );

  // Auto-select top founder on initial load for desktop three-column view
  useEffect(() => {
    if (!selectedPersonId && sortedItems.length > 0) {
      setSelectedPersonId(sortedItems[0].personId);
    }
  }, [sortedItems, selectedPersonId]);

  const toggleSort = (nextField: SortField) => {
    if (sortField === nextField) {
      setSortAsc((v) => !v);
    } else {
      setSortField(nextField);
      setSortAsc(true);
    }
  };

  const sendableVisibleIds = useMemo(
    () => sortedItems.filter((r) => r.sendable).map((r) => r.personId),
    [sortedItems]
  );

  const toggleRowChecked = (personId: string) => {
    setCheckedIds((prev) =>
      prev.includes(personId)
        ? prev.filter((id) => id !== personId)
        : [...prev, personId]
    );
  };

  const runBulkGenerate = async () => {
    if (checkedIds.length === 0) return;
    cancelBatchRef.current = false;
    const queue = [...checkedIds];
    setBatchProgress({ done: 0, total: queue.length, running: true });

    let completed = 0;
    for (const pid of queue) {
      if (cancelBatchRef.current) break;
      try {
        await apiClient.generateDrafts({
          personIds: [pid],
          template: bulkTemplate,
          tone: bulkTone,
          resumeAttached: true,
        });
      } catch {
        // Individual skip/error does not crash remaining batch
      }
      completed += 1;
      setBatchProgress({ done: completed, total: queue.length, running: true });
    }

    const wasCancelled = cancelBatchRef.current;
    setBatchProgress(null);
    setCheckedIds([]);
    if (!wasCancelled && completed > 0) {
      navigate("/drafts");
    }
  };

  return (
    <div className="space-y-4">
      {/* Header Summary Bar */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">
            Indian Startup Founders
          </h1>
          <p className="text-xs text-slate-600">
            {data
              ? `Showing ${data.filteredCount} of ${data.totalFounders} founders · ${data.sendableCount} currently sendable (public/usable email & not Do-Not-Contact)`
              : "Loading founder index..."}
          </p>
        </div>

        {data && !data.profileConfirmed && (
          <div className="flex items-center gap-3 rounded-xl border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs text-amber-900">
            <ShieldAlert className="h-4 w-4 shrink-0 text-amber-700" />
            <span>Confirm your CV &amp; answers to unlock 100-pt match scores.</span>
            <Link to="/profile">
              <Button size="sm">
                <UserCheck className="h-3.5 w-3.5" />
                Complete Profile
              </Button>
            </Link>
          </div>
        )}
      </div>

      {/* Bulk Draft Generation Bar with Live Progress & Cancel */}
      {(checkedIds.length > 0 || batchProgress) && (
        <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-teal-200 bg-teal-50/90 px-4 py-2.5 text-xs text-teal-950">
          {batchProgress ? (
            <>
              <div className="flex flex-1 items-center gap-3">
                <span className="font-semibold">
                  Generating grounded drafts: {batchProgress.done} /{" "}
                  {batchProgress.total}
                </span>
                <div className="h-2 max-w-xs flex-1 overflow-hidden rounded-full bg-teal-200">
                  <div
                    className="h-full bg-teal-700 transition-all"
                    style={{
                      width: `${Math.round((batchProgress.done / Math.max(1, batchProgress.total)) * 100)}%`,
                    }}
                  />
                </div>
              </div>
              <Button
                size="sm"
                variant="destructive"
                type="button"
                onClick={() => {
                  cancelBatchRef.current = true;
                }}
              >
                <X className="h-3.5 w-3.5" />
                Cancel Batch
              </Button>
            </>
          ) : (
            <>
              <div className="flex flex-wrap items-center gap-2.5">
                <span className="font-semibold">
                  {checkedIds.length} sendable founder(s) selected
                </span>
                <select
                  aria-label="Bulk template"
                  value={bulkTemplate}
                  onChange={(e) =>
                    setBulkTemplate(e.target.value as DraftTemplate)
                  }
                  className="h-8 rounded-md border border-teal-300 bg-white px-2 text-xs text-slate-800"
                >
                  <option value="initial_outreach">Initial Outreach</option>
                  <option value="follow_up">Follow-Up</option>
                  <option value="meeting_request">Meeting Request</option>
                  <option value="referral_request">Referral Request</option>
                </select>
                <select
                  aria-label="Bulk tone"
                  value={bulkTone}
                  onChange={(e) => setBulkTone(e.target.value as DraftTone)}
                  className="h-8 rounded-md border border-teal-300 bg-white px-2 text-xs text-slate-800"
                >
                  <option value="warm">Warm</option>
                  <option value="professional">Professional</option>
                  <option value="concise">Concise</option>
                  <option value="ambitious">Ambitious</option>
                </select>
              </div>
              <div className="flex items-center gap-2">
                <Button
                  size="sm"
                  variant="ghost"
                  type="button"
                  onClick={() => setCheckedIds([])}
                >
                  Clear
                </Button>
                <Button
                  size="sm"
                  type="button"
                  disabled={!data?.profileConfirmed}
                  title={
                    data?.profileConfirmed
                      ? "Generate validated drafts for selected founders"
                      : "Confirm your Profile first"
                  }
                  onClick={runBulkGenerate}
                >
                  <MailPlus className="h-3.5 w-3.5" />
                  Generate {checkedIds.length} Draft(s)
                </Button>
              </div>
            </>
          )}
        </div>
      )}

      {/* Desktop Three-Column Layout: Filters (2) | Ranked Table (6) | Profile Drawer (4) */}
      <div className="grid gap-5 xl:grid-cols-12">
        <div className="xl:col-span-2">
          <PeopleFilters
            filters={filters}
            options={
              data?.filterOptions ?? { sectors: [], cities: [], stages: [] }
            }
            profileConfirmed={Boolean(data?.profileConfirmed)}
            onChange={setFilters}
            onReset={() => setFilters({ sendableOnly: false, minScore: 0 })}
          />
        </div>

        <div className="min-w-0 xl:col-span-6">
          <Card className="overflow-hidden">
            {isLoading ? (
              <div className="space-y-2 p-4">
                {Array.from({ length: 7 }).map((_, i) => (
                  <div
                    key={i}
                    className="h-12 animate-pulse rounded-lg bg-slate-100"
                  />
                ))}
              </div>
            ) : error ? (
              <div className="p-8 text-center text-sm text-rose-700">
                Failed to load founders:{" "}
                {error instanceof Error ? error.message : "Unknown error"}
              </div>
            ) : sortedItems.length === 0 ? (
              <div className="p-10 text-center">
                <p className="text-sm font-medium text-slate-800">
                  No founders match the current filters.
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Try lowering minimum score or clearing city/sector filters.
                </p>
                <Button
                  variant="outline"
                  size="sm"
                  type="button"
                  className="mt-4"
                  onClick={() => setFilters({ sendableOnly: false, minScore: 0 })}
                >
                  Clear all filters
                </Button>
              </div>
            ) : (
              <div className="max-h-[calc(100vh-11rem)] overflow-auto">
                <table className="w-full border-collapse text-left text-xs">
                  <thead className="sticky top-0 z-10 border-b border-slate-200 bg-slate-50 text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                    <tr>
                      <th className="w-8 px-2.5 py-2.5">
                        <input
                          type="checkbox"
                          aria-label="Select top 5 visible sendable founders"
                          checked={
                            checkedIds.length > 0 &&
                            sendableVisibleIds
                              .slice(0, 5)
                              .every((id) => checkedIds.includes(id))
                          }
                          onChange={(e) => {
                            if (e.target.checked) {
                              setCheckedIds(sendableVisibleIds.slice(0, 5));
                            } else {
                              setCheckedIds([]);
                            }
                          }}
                          className="h-3.5 w-3.5 rounded border-slate-300 accent-teal-700"
                        />
                      </th>
                      <th className="px-3 py-2.5">
                        <button
                          type="button"
                          onClick={() => toggleSort("rank")}
                          className="inline-flex items-center gap-1 hover:text-slate-900 cursor-pointer"
                        >
                          #
                          <ArrowUpDown className="h-3 w-3" />
                        </button>
                      </th>
                      <th className="px-3 py-2.5">
                        <button
                          type="button"
                          onClick={() => toggleSort("name")}
                          className="inline-flex items-center gap-1 hover:text-slate-900 cursor-pointer"
                        >
                          Founder &amp; Role
                          <ArrowUpDown className="h-3 w-3" />
                        </button>
                      </th>
                      <th className="px-3 py-2.5">
                        <button
                          type="button"
                          onClick={() => toggleSort("startup")}
                          className="inline-flex items-center gap-1 hover:text-slate-900 cursor-pointer"
                        >
                          Startup · City
                          <ArrowUpDown className="h-3 w-3" />
                        </button>
                      </th>
                      <th className="px-3 py-2.5">Top Connection</th>
                      <th className="px-3 py-2.5">
                        <button
                          type="button"
                          onClick={() => toggleSort("score")}
                          className="inline-flex items-center gap-1 hover:text-slate-900 cursor-pointer"
                        >
                          Score
                          <ArrowUpDown className="h-3 w-3" />
                        </button>
                      </th>
                      <th className="hidden px-3 py-2.5 2xl:table-cell">Reason</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-slate-100">
                    {sortedItems.map((row) => {
                      const isSelected = row.personId === selectedPersonId;
                      return (
                        <tr
                          key={row.personId}
                          tabIndex={0}
                          onClick={() => setSelectedPersonId(row.personId)}
                          onKeyDown={(e) => {
                            if (e.key === "Enter" || e.key === " ") {
                              e.preventDefault();
                              setSelectedPersonId(row.personId);
                            }
                          }}
                          className={cn(
                            "cursor-pointer transition-colors focus:outline-none focus:bg-teal-50/70",
                            isSelected
                              ? "bg-teal-50/60"
                              : "hover:bg-slate-50",
                            row.doNotContact && "opacity-55"
                          )}
                        >
                          <td
                            className="px-2.5 py-3"
                            onClick={(e) => e.stopPropagation()}
                          >
                            <input
                              type="checkbox"
                              disabled={!row.sendable}
                              aria-label={`Select ${row.name}`}
                              checked={checkedIds.includes(row.personId)}
                              onChange={() => toggleRowChecked(row.personId)}
                              className="h-3.5 w-3.5 rounded border-slate-300 accent-teal-700 disabled:opacity-30"
                            />
                          </td>
                          <td className="px-3 py-3 font-medium tabular-nums text-slate-500">
                            {row.rank}
                          </td>
                          <td className="px-3 py-3">
                            <div className="font-semibold text-slate-900">
                              {row.name}
                            </div>
                            <div className="text-[11px] text-slate-500">
                              {row.role}
                            </div>
                            <div className="mt-1">
                              <EmailStatusBadge email={row.email} />
                            </div>
                          </td>
                          <td className="px-3 py-3">
                            <div className="font-medium text-slate-900">
                              {row.startupName}
                            </div>
                            <div className="mt-0.5 text-[11px] text-slate-500">
                              {row.city} · {row.stage}
                            </div>
                          </td>
                          <td className="px-3 py-3">
                            {row.topSharedConnection ? (
                              <div className="flex flex-wrap items-center gap-1">
                                <ConnectionBadge
                                  connection={row.topSharedConnection}
                                />
                                {row.extraConnectionCount > 0 && (
                                  <Badge variant="neutral" className="px-1.5 py-0 text-[10px]">
                                    +{row.extraConnectionCount}
                                  </Badge>
                                )}
                              </div>
                            ) : (
                              <span className="text-slate-400">—</span>
                            )}
                          </td>
                          <td className="px-3 py-3">
                            <ScoreRing
                              score={row.score}
                              confirmed={Boolean(data?.profileConfirmed)}
                            />
                          </td>
                          <td className="hidden max-w-xs px-3 py-3 text-[11px] text-slate-600 2xl:table-cell">
                            <span className="line-clamp-2">{row.reason}</span>
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>
            )}
          </Card>
        </div>

        <div className="xl:col-span-4">
          <FounderDrawer
            personId={selectedPersonId}
            profileConfirmed={Boolean(data?.profileConfirmed)}
          />
        </div>
      </div>
    </div>
  );
}
