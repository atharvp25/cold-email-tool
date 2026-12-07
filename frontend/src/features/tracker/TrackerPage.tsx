import {
  Bell,
  CheckCircle2,
  History,
  Info,
  MessageSquare,
  TrendingUp,
} from "lucide-react";
import { useMemo, useState } from "react";
import { Link } from "react-router-dom";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { AuditTrailPanel } from "@/features/tracker/AuditTrailPanel";
import {
  useAnalytics,
  useTracker,
  useTrackerMutations,
} from "@/hooks/useTracker";
import { cn } from "@/lib/utils";
import type { TrackerCardItem, TrackerStage } from "@/types/api";

export const STAGE_META: { id: TrackerStage; label: string; accent: string }[] = [
  { id: "new", label: "New", accent: "bg-slate-400" },
  { id: "drafted", label: "Drafted", accent: "bg-sky-500" },
  { id: "approved", label: "Approved", accent: "bg-teal-600" },
  { id: "sent", label: "Sent", accent: "bg-indigo-600" },
  { id: "replied", label: "Replied", accent: "bg-emerald-600" },
  { id: "call_booked", label: "Call booked", accent: "bg-emerald-700" },
  { id: "chat_done", label: "Chat done", accent: "bg-teal-800" },
  { id: "not_interested", label: "Not interested", accent: "bg-amber-500" },
  { id: "archived", label: "Archived", accent: "bg-slate-300" },
];

export function groupCardsByStage(
  items: TrackerCardItem[]
): Record<TrackerStage, TrackerCardItem[]> {
  const grouped = Object.fromEntries(
    STAGE_META.map((s) => [s.id, [] as TrackerCardItem[]])
  ) as Record<TrackerStage, TrackerCardItem[]>;
  for (const card of items) {
    if (grouped[card.stage]) {
      grouped[card.stage].push(card);
    }
  }
  return grouped;
}

export function TrackerPage() {
  const { data: tracker, isLoading } = useTracker();
  const { data: analytics } = useAnalytics();
  const [selectedPersonId, setSelectedPersonId] = useState<string | null>(null);
  const { updateStage } = useTrackerMutations(selectedPersonId);

  const items = tracker?.items ?? [];
  const grouped = useMemo(() => groupCardsByStage(items), [items]);
  const activeCard = items.find((c) => c.personId === selectedPersonId) ?? null;

  return (
    <div className="space-y-5">
      {/* Header & Reply-Detection Honesty Note */}
      <div className="flex flex-wrap items-center justify-between gap-3">
        <div>
          <h1 className="text-xl font-semibold text-slate-900">
            Outreach Tracker &amp; Analytics
          </h1>
          <p className="text-xs text-slate-600">
            9-stage pipeline with manual stage updates, follow-up reminders, and full
            audit trail.
          </p>
        </div>

        <div className="flex items-center gap-2 rounded-lg border border-slate-200 bg-white px-3 py-1.5 text-[11px] text-slate-600">
          <Info className="h-3.5 w-3.5 shrink-0 text-teal-700" />
          <span>
            Reply detection is manual (use <strong>Mark Replied</strong> on Sent
            cards; IMAP `In-Reply-To` polling design documented in `KNOWN_LIMITATIONS.md`).
          </span>
        </div>
      </div>

      {/* Analytics-Lite Summary Cards */}
      <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
        <Card className="p-4">
          <div className="text-xs font-medium text-slate-500">Sent Outreach</div>
          <div className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
            {analytics?.sentCount ?? 0}
          </div>
          <div className="mt-1 text-[11px] text-slate-500">
            {analytics?.totalTracked ?? 0} founders tracked ·{" "}
            {analytics?.approvedCount ?? 0} approved ready
          </div>
        </Card>

        <Card className="p-4">
          <div className="text-xs font-medium text-slate-500">Replied &amp; Calls</div>
          <div className="mt-1 flex items-baseline gap-2">
            <span className="text-2xl font-bold tabular-nums text-emerald-700">
              {analytics?.repliedCount ?? 0}
            </span>
            <span className="text-xs text-slate-500">
              ({analytics?.callBookedCount ?? 0} calls booked)
            </span>
          </div>
          <div className="mt-1 text-[11px] text-slate-500">
            Tracked via manual Mark Replied updates
          </div>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Reply Rate</span>
            <TrendingUp className="h-3.5 w-3.5 text-teal-700" />
          </div>
          <div className="mt-1 text-2xl font-bold tabular-nums text-teal-700">
            {analytics?.replyRatePct ?? 0}%
          </div>
          <div className="mt-1 text-[11px] text-slate-500">
            Best hook:{" "}
            <strong className="text-slate-800">
              {analytics?.bestConnectionType || "Send first batch to measure"}
            </strong>
          </div>
        </Card>

        <Card className="p-4">
          <div className="flex items-center justify-between text-xs font-medium text-slate-500">
            <span>Follow-Up Reminders</span>
            <Bell className="h-3.5 w-3.5 text-amber-600" />
          </div>
          <div className="mt-1 text-2xl font-bold tabular-nums text-slate-900">
            {analytics?.dueRemindersCount ?? 0}
          </div>
          <div className="mt-1 text-[11px] text-slate-500">
            Due or overdue follow-up dates
          </div>
        </Card>
      </div>

      {/* Connection Performance Breakdown (when sends exist) */}
      {analytics && analytics.connectionPerformance.length > 0 && (
        <Card className="p-4">
          <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Performance by Shared Connection Type
          </h2>
          <div className="mt-2.5 flex flex-wrap gap-2.5">
            {analytics.connectionPerformance.map((cp) => (
              <div
                key={cp.connectionType}
                className="flex items-center gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-1.5 text-xs"
              >
                <span className="font-semibold text-slate-800">
                  {cp.connectionType}
                </span>
                <span className="text-slate-500">
                  {cp.replied}/{cp.sent} replied ({cp.replyRatePct}%)
                </span>
              </div>
            ))}
          </div>
        </Card>
      )}

      {/* Main Kanban + Optional Audit Trail Side Panel */}
      {isLoading ? (
        <div className="grid grid-cols-3 gap-4">
          <div className="h-64 animate-pulse rounded-xl bg-slate-200/70" />
          <div className="h-64 animate-pulse rounded-xl bg-slate-200/70" />
          <div className="h-64 animate-pulse rounded-xl bg-slate-200/70" />
        </div>
      ) : items.length === 0 ? (
        <Card className="p-12 text-center">
          <h2 className="text-base font-semibold text-slate-900">
            No founders in your outreach pipeline yet
          </h2>
          <p className="mx-auto mt-1 max-w-md text-xs text-slate-600">
            Add founders from the People drawer or generate your first outreach draft
            to start tracking stages, reminders, and reply rates.
          </p>
          <Link to="/people" className="mt-4 inline-block">
            <Button>Go to Ranked Founders</Button>
          </Link>
        </Card>
      ) : (
        <div className="grid gap-5 xl:grid-cols-12">
          <div
            className={cn(
              "overflow-x-auto pb-3",
              activeCard ? "xl:col-span-8" : "xl:col-span-12"
            )}
          >
            <div className="flex min-w-max gap-3.5">
              {STAGE_META.map((stage) => {
                const colCards = grouped[stage.id] ?? [];
                return (
                  <section
                    key={stage.id}
                    aria-label={`${stage.label} stage`}
                    className="flex w-64 shrink-0 flex-col rounded-xl border border-slate-200 bg-slate-100/70 p-3"
                  >
                    <div className="mb-3 flex items-center justify-between">
                      <div className="flex items-center gap-2">
                        <span
                          className={cn("h-2 w-2 rounded-full", stage.accent)}
                        />
                        <h3 className="text-xs font-semibold text-slate-800">
                          {stage.label}
                        </h3>
                      </div>
                      <Badge variant="neutral" className="px-1.5 py-0 text-[10px]">
                        {colCards.length}
                      </Badge>
                    </div>

                    <div className="space-y-2.5">
                      {colCards.length === 0 ? (
                        <div className="rounded-lg border border-dashed border-slate-200 p-4 text-center text-[11px] text-slate-400">
                          Empty
                        </div>
                      ) : (
                        colCards.map((card) => {
                          const isSelected = card.personId === selectedPersonId;
                          return (
                            <div
                              key={card.personId}
                              className={cn(
                                "rounded-xl border bg-white p-3 shadow-2xs transition-colors",
                                isSelected
                                  ? "border-teal-600 ring-1 ring-teal-600"
                                  : "border-slate-200 hover:border-slate-300"
                              )}
                            >
                              <div className="flex items-start justify-between gap-2">
                                <div className="min-w-0">
                                  <div className="truncate text-xs font-semibold text-slate-900">
                                    {card.founderName}
                                  </div>
                                  <div className="truncate text-[11px] text-slate-500">
                                    {card.startupName} · {card.startupCity}
                                  </div>
                                </div>
                                <button
                                  type="button"
                                  onClick={() => setSelectedPersonId(card.personId)}
                                  title="Inspect notes & audit trail"
                                  className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-teal-700 cursor-pointer"
                                >
                                  <History className="h-3.5 w-3.5" />
                                </button>
                              </div>

                              {card.sharedConnection && (
                                <div className="mt-2">
                                  <Badge
                                    variant="indigo"
                                    className="max-w-full truncate text-[10px]"
                                  >
                                    {card.sharedConnection}
                                  </Badge>
                                </div>
                              )}

                              {card.latestNote && (
                                <p className="mt-2 line-clamp-2 text-[11px] text-slate-600">
                                  {card.latestNote}
                                </p>
                              )}

                              {card.nextReminderAt && (
                                <div
                                  className={cn(
                                    "mt-2 inline-flex items-center gap-1 rounded px-1.5 py-0.5 text-[10px] font-medium",
                                    card.reminderOverdue
                                      ? "bg-rose-50 text-rose-700"
                                      : "bg-amber-50 text-amber-800"
                                  )}
                                >
                                  <Bell className="h-3 w-3" />
                                  {card.reminderOverdue ? "Due: " : "Remind: "}
                                  {new Date(card.nextReminderAt).toLocaleDateString()}
                                </div>
                              )}

                              <div className="mt-3 space-y-1.5 border-t border-slate-100 pt-2">
                                {card.stage === "sent" && (
                                  <Button
                                    size="sm"
                                    type="button"
                                    disabled={updateStage.isPending}
                                    onClick={() =>
                                      updateStage.mutate({
                                        personId: card.personId,
                                        stage: "replied",
                                      })
                                    }
                                    className="h-7 w-full text-[11px]"
                                  >
                                    <MessageSquare className="h-3 w-3" />
                                    Mark Replied
                                  </Button>
                                )}

                                {card.stage === "replied" && (
                                  <Button
                                    size="sm"
                                    variant="secondary"
                                    type="button"
                                    disabled={updateStage.isPending}
                                    onClick={() =>
                                      updateStage.mutate({
                                        personId: card.personId,
                                        stage: "call_booked",
                                      })
                                    }
                                    className="h-7 w-full text-[11px]"
                                  >
                                    <CheckCircle2 className="h-3 w-3" />
                                    Book Call
                                  </Button>
                                )}

                                <select
                                  aria-label={`Change stage for ${card.founderName}`}
                                  value={card.stage}
                                  disabled={updateStage.isPending}
                                  onChange={(e) =>
                                    updateStage.mutate({
                                      personId: card.personId,
                                      stage: e.target.value as TrackerStage,
                                    })
                                  }
                                  className="h-7 w-full rounded-md border border-slate-200 bg-slate-50 px-2 text-[11px] text-slate-700 focus:outline-none focus:ring-2 focus:ring-teal-700"
                                >
                                  {STAGE_META.map((opt) => (
                                    <option key={opt.id} value={opt.id}>
                                      Move to: {opt.label}
                                    </option>
                                  ))}
                                </select>
                              </div>
                            </div>
                          );
                        })
                      )}
                    </div>
                  </section>
                );
              })}
            </div>
          </div>

          {activeCard && (
            <div className="xl:col-span-4">
              <AuditTrailPanel
                card={activeCard}
                onClose={() => setSelectedPersonId(null)}
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
