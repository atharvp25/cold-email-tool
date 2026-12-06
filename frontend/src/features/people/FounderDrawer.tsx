import {
  Ban,
  BookmarkPlus,
  Calendar,
  ExternalLink,
  MailPlus,
  Trash2,
  X,
} from "lucide-react";
import { useState } from "react";
import { useNavigate } from "react-router-dom";
import { ConnectionBadge } from "@/components/badges/ConnectionBadge";
import { EmailStatusBadge } from "@/components/badges/EmailStatusBadge";
import { ScoreRing } from "@/components/badges/ScoreRing";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { usePeopleMutations, usePersonDetail } from "@/hooks/usePeople";

interface FounderDrawerProps {
  personId: string | null;
  profileConfirmed: boolean;
  onClose?: () => void;
}

export function FounderDrawer({
  personId,
  profileConfirmed,
  onClose,
}: FounderDrawerProps) {
  const navigate = useNavigate();
  const { data: detail, isLoading } = usePersonDetail(personId);
  const { toggleDnc, addToTracker, addNote, deleteNote } =
    usePeopleMutations(personId);

  const [noteText, setNoteText] = useState("");
  const [reminderDate, setReminderDate] = useState("");

  if (!personId) {
    return (
      <Card className="flex h-fit flex-col items-center justify-center p-8 text-center">
        <p className="text-sm font-medium text-slate-800">
          Select a founder to inspect details
        </p>
        <p className="mt-1 text-xs text-slate-500">
          View full 100-point breakdown, public source links, email status, notes, and
          outreach actions.
        </p>
      </Card>
    );
  }

  if (isLoading || !detail) {
    return (
      <Card className="space-y-4 p-5">
        <div className="h-16 animate-pulse rounded-lg bg-slate-200/70" />
        <div className="h-32 animate-pulse rounded-lg bg-slate-200/70" />
        <div className="h-28 animate-pulse rounded-lg bg-slate-200/70" />
      </Card>
    );
  }

  const { row } = detail;

  const handleCreateNote = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = noteText.trim();
    if (!trimmed) return;
    await addNote.mutateAsync({
      personId: row.personId,
      text: trimmed,
      reminderAt: reminderDate ? new Date(reminderDate).toISOString() : null,
    });
    setNoteText("");
    setReminderDate("");
  };

  return (
    <Card className="max-h-[calc(100vh-7rem)] space-y-5 overflow-y-auto p-5">
      {/* Header */}
      <div className="flex items-start justify-between gap-3 border-b border-slate-100 pb-4">
        <div className="min-w-0">
          <div className="flex flex-wrap items-center gap-2">
            <h2 className="text-base font-semibold text-slate-900">{row.name}</h2>
            {row.doNotContact && (
              <Badge variant="amber">Do Not Contact</Badge>
            )}
          </div>
          <p className="mt-0.5 text-xs text-slate-600">
            {row.role} at{" "}
            <a
              href={row.startupWebsite}
              target="_blank"
              rel="noreferrer"
              className="font-medium text-teal-700 hover:underline"
            >
              {row.startupName}
            </a>
          </p>
          <div className="mt-2 flex flex-wrap items-center gap-1.5">
            <Badge variant="neutral">{row.city}</Badge>
            <Badge variant="neutral">{row.stage}</Badge>
            {row.teamSize && <Badge variant="neutral">{row.teamSize} people</Badge>}
            <EmailStatusBadge email={row.email} />
          </div>
        </div>

        <div className="flex items-center gap-2">
          <ScoreRing score={row.score} confirmed={profileConfirmed} />
          {onClose && (
            <button
              type="button"
              onClick={onClose}
              aria-label="Close drawer"
              className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700 xl:hidden cursor-pointer"
            >
              <X className="h-4 w-4" />
            </button>
          )}
        </div>
      </div>

      {/* Primary Actions */}
      <div className="flex flex-wrap gap-2">
        <Button
          size="sm"
          type="button"
          disabled={!row.sendable}
          title={
            row.sendable
              ? "Generate a grounded outreach draft"
              : "Requires usable email and not marked Do-Not-Contact"
          }
          onClick={() => navigate(`/drafts?personId=${row.personId}`)}
        >
          <MailPlus className="h-3.5 w-3.5" />
          {detail.drafts.length > 0 ? "Regenerate / Edit Draft" : "Generate Draft"}
        </Button>

        <Button
          size="sm"
          variant="secondary"
          type="button"
          disabled={addToTracker.isPending}
          onClick={() => addToTracker.mutate({ personId: row.personId, stage: "new" })}
        >
          <BookmarkPlus className="h-3.5 w-3.5" />
          {row.trackerStage ? `Tracker: ${row.trackerStage}` : "Add to Tracker"}
        </Button>

        <Button
          size="sm"
          variant="outline"
          type="button"
          disabled={toggleDnc.isPending}
          onClick={() =>
            toggleDnc.mutate({
              personId: row.personId,
              doNotContact: !row.doNotContact,
            })
          }
          className={row.doNotContact ? "border-amber-300 text-amber-800" : "text-rose-700"}
        >
          <Ban className="h-3.5 w-3.5" />
          {row.doNotContact ? "Clear Do-Not-Contact" : "Do Not Contact"}
        </Button>
      </div>

      {/* Connection Badges */}
      {row.connections.length > 0 && (
        <div className="space-y-1.5">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Shared Connections &amp; Fit
          </h3>
          <div className="flex flex-wrap gap-1.5">
            {row.connections.map((c, idx) => (
              <ConnectionBadge key={`${c.kind}-${idx}`} connection={c} />
            ))}
          </div>
        </div>
      )}

      {/* 100-Point Score Breakdown */}
      {profileConfirmed && row.breakdown.length > 0 && (
        <div className="space-y-2 rounded-xl border border-slate-100 bg-slate-50/70 p-3.5">
          <div className="flex items-center justify-between text-xs">
            <span className="font-semibold uppercase tracking-wider text-slate-500">
              Deterministic Score Breakdown
            </span>
            <span className="font-semibold text-slate-900">{row.score} / 100</span>
          </div>
          <div className="space-y-2.5 pt-1">
            {row.breakdown.map((b) => {
              const pct = Math.round((b.points / Math.max(1, b.maxPoints)) * 100);
              return (
                <div key={b.key} className="space-y-1">
                  <div className="flex items-center justify-between text-xs">
                    <span className="font-medium text-slate-700">{b.label}</span>
                    <span className="font-semibold tabular-nums text-slate-900">
                      {b.points}/{b.maxPoints}
                    </span>
                  </div>
                  <div className="h-1.5 w-full overflow-hidden rounded-full bg-slate-200">
                    <div
                      className="h-full rounded-full bg-teal-700 transition-all"
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                  <p className="text-[11px] text-slate-500">{b.reason}</p>
                </div>
              );
            })}
          </div>
        </div>
      )}

      {/* Startup & Founder Details */}
      <div className="space-y-3 text-xs leading-relaxed text-slate-700">
        <div>
          <h3 className="font-semibold uppercase tracking-wider text-slate-500">
            What {row.startupName} Builds
          </h3>
          <p className="mt-1 text-slate-800">{detail.startupDescription}</p>
        </div>

        <div>
          <h3 className="font-semibold uppercase tracking-wider text-slate-500">
            Student Engineering Angle
          </h3>
          <p className="mt-1 text-slate-700">{detail.whyIWouldJoin}</p>
        </div>

        {row.hiringSignal && (
          <div>
            <h3 className="font-semibold uppercase tracking-wider text-slate-500">
              Hiring Signal
            </h3>
            <p className="mt-1 text-teal-800">{row.hiringSignal}</p>
          </div>
        )}

        <div className="grid grid-cols-2 gap-3 rounded-lg border border-slate-100 bg-slate-50 p-3">
          <div>
            <div className="font-semibold text-slate-500">Founder Education</div>
            <div className="mt-0.5 text-slate-800">
              {detail.founderEducation.length > 0
                ? detail.founderEducation.join(", ")
                : "Not stated on public page"}
            </div>
          </div>
          <div>
            <div className="font-semibold text-slate-500">Past Companies</div>
            <div className="mt-0.5 text-slate-800">
              {detail.founderPastCompanies.length > 0
                ? detail.founderPastCompanies.join(", ")
                : "Not stated on public page"}
            </div>
          </div>
        </div>

        {/* Email Candidates */}
        <div>
          <h3 className="font-semibold uppercase tracking-wider text-slate-500">
            Email Candidates
          </h3>
          {detail.emailCandidates.length === 0 ? (
            <p className="mt-1 text-slate-500">
              No public email on site. Phase 4 `find_emails.py` adds pattern + DNS MX checks.
            </p>
          ) : (
            <ul className="mt-1.5 space-y-1">
              {detail.emailCandidates.map((ec, i) => (
                <li
                  key={`${ec.address}-${i}`}
                  className="flex items-center justify-between rounded border border-slate-200 bg-white px-2.5 py-1.5"
                >
                  <span className="font-mono text-[11px] text-slate-800">
                    {ec.address}
                  </span>
                  <EmailStatusBadge email={ec} />
                </li>
              ))}
            </ul>
          )}
        </div>

        {/* Source Provenance Links */}
        <div className="flex flex-wrap items-center gap-3 border-t border-slate-100 pt-3">
          <a
            href={row.startupWebsite}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 font-medium text-teal-700 hover:underline"
          >
            Website ({row.startupDomain})
            <ExternalLink className="h-3 w-3" />
          </a>
          <a
            href={detail.startupSourceUrl}
            target="_blank"
            rel="noreferrer"
            className="inline-flex items-center gap-1 font-medium text-slate-600 hover:text-slate-900 hover:underline"
          >
            Source: {detail.startupSourceName}
            <ExternalLink className="h-3 w-3" />
          </a>
        </div>
      </div>

      {/* Notes & Reminders */}
      <div className="space-y-2.5 border-t border-slate-100 pt-4">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
          Notes &amp; Follow-up Reminders
        </h3>
        <form onSubmit={handleCreateNote} className="space-y-2">
          <Input
            value={noteText}
            onChange={(e) => setNoteText(e.target.value)}
            placeholder="Add research note or talking point..."
            className="h-8 text-xs"
          />
          <div className="flex items-center gap-2">
            <div className="relative flex-1">
              <Calendar className="pointer-events-none absolute top-2 left-2.5 h-3.5 w-3.5 text-slate-400" />
              <Input
                type="date"
                value={reminderDate}
                onChange={(e) => setReminderDate(e.target.value)}
                aria-label="Optional follow-up reminder date"
                className="h-8 pl-8 text-xs"
              />
            </div>
            <Button size="sm" type="submit" disabled={addNote.isPending}>
              Save Note
            </Button>
          </div>
        </form>

        {detail.notes.length > 0 && (
          <ul className="space-y-1.5 pt-1">
            {detail.notes.map((n) => (
              <li
                key={n.id}
                className="flex items-start justify-between gap-2 rounded-lg border border-slate-200 bg-slate-50 px-3 py-2 text-xs"
              >
                <div>
                  <p className="text-slate-800">{n.text}</p>
                  {n.reminderAt && (
                    <p className="mt-0.5 text-[11px] font-medium text-amber-800">
                      Reminder: {new Date(n.reminderAt).toLocaleDateString()}
                    </p>
                  )}
                </div>
                <button
                  type="button"
                  onClick={() => deleteNote.mutate(n.id)}
                  aria-label="Delete note"
                  className="rounded p-1 text-slate-400 hover:text-rose-600 cursor-pointer"
                >
                  <Trash2 className="h-3.5 w-3.5" />
                </button>
              </li>
            ))}
          </ul>
        )}
      </div>

      {/* Draft History */}
      <div className="space-y-1.5 border-t border-slate-100 pt-4">
        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
          Draft History ({detail.drafts.length})
        </h3>
        {detail.drafts.length === 0 ? (
          <p className="text-xs text-slate-400">No drafts generated for {row.name} yet.</p>
        ) : (
          <ul className="space-y-1.5">
            {detail.drafts.map((d) => (
              <li
                key={d.id}
                className="flex items-center justify-between rounded-lg border border-slate-200 px-3 py-2 text-xs"
              >
                <span className="truncate font-medium text-slate-800">{d.subject}</span>
                <Badge variant="neutral">{d.status}</Badge>
              </li>
            ))}
          </ul>
        )}
      </div>
    </Card>
  );
}
