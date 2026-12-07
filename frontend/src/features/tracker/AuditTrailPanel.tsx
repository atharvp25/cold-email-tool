import { Calendar, Clock, History, X } from "lucide-react";
import { useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import { usePersonAuditEvents, useTrackerMutations } from "@/hooks/useTracker";
import type { TrackerCardItem } from "@/types/api";

interface AuditTrailPanelProps {
  card: TrackerCardItem;
  onClose: () => void;
}

function formatEventTitle(type: string): string {
  const map: Record<string, string> = {
    draft_generated: "Draft generated",
    draft_edited: "Draft edited",
    draft_regenerated: "Draft regenerated",
    draft_approved: "Draft approved by student",
    draft_sent_smtp: "Test email sent via SMTP",
    draft_marked_sent: "Marked as sent",
    smtp_unavailable_compose_offered: "SMTP unavailable — safe compose link shown",
    stage_changed: "Pipeline stage updated",
    tracker_stage_set: "Added to tracker",
    note_added: "Note added",
    do_not_contact_changed: "Do-Not-Contact updated",
  };
  return map[type] ?? type;
}

export function AuditTrailPanel({ card, onClose }: AuditTrailPanelProps) {
  const { data: events, isLoading } = usePersonAuditEvents(card.personId);
  const { addNote } = useTrackerMutations(card.personId);
  const [noteText, setNoteText] = useState("");
  const [reminderDate, setReminderDate] = useState("");

  const handleSaveNote = async (e: React.FormEvent) => {
    e.preventDefault();
    const trimmed = noteText.trim();
    if (!trimmed) return;
    await addNote.mutateAsync({
      personId: card.personId,
      text: trimmed,
      reminderAt: reminderDate ? new Date(reminderDate).toISOString() : null,
    });
    setNoteText("");
    setReminderDate("");
  };

  return (
    <Card className="space-y-4 p-5">
      <div className="flex items-start justify-between gap-2 border-b border-slate-100 pb-3">
        <div>
          <h3 className="text-sm font-semibold text-slate-900">
            {card.founderName} · {card.startupName}
          </h3>
          <p className="text-xs text-slate-500">
            {card.founderRole} · {card.startupCity}
          </p>
        </div>
        <button
          type="button"
          onClick={onClose}
          aria-label="Close audit trail panel"
          className="rounded p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700 cursor-pointer"
        >
          <X className="h-4 w-4" />
        </button>
      </div>

      {/* Add Note & Follow-up Reminder */}
      <form onSubmit={handleSaveNote} className="space-y-2">
        <label className="block text-xs font-semibold uppercase tracking-wider text-slate-500">
          Add Note / Follow-Up Reminder
        </label>
        <Input
          value={noteText}
          onChange={(e) => setNoteText(e.target.value)}
          placeholder="Log call takeaways or next follow-up..."
          className="h-8 text-xs"
        />
        <div className="flex items-center gap-2">
          <div className="relative flex-1">
            <Calendar className="pointer-events-none absolute top-2 left-2.5 h-3.5 w-3.5 text-slate-400" />
            <Input
              type="date"
              value={reminderDate}
              onChange={(e) => setReminderDate(e.target.value)}
              aria-label="Follow-up reminder date"
              className="h-8 pl-8 text-xs"
            />
          </div>
          <Button size="sm" type="submit" disabled={addNote.isPending}>
            Save
          </Button>
        </div>
      </form>

      {/* Immutable Audit Trail */}
      <div className="space-y-2 border-t border-slate-100 pt-3">
        <h4 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
          <History className="h-3.5 w-3.5 text-teal-700" />
          Audit Trail ({events?.length ?? 0})
        </h4>

        {isLoading ? (
          <div className="space-y-2">
            <div className="h-10 animate-pulse rounded bg-slate-100" />
            <div className="h-10 animate-pulse rounded bg-slate-100" />
          </div>
        ) : !events || events.length === 0 ? (
          <p className="text-xs text-slate-400">No events logged yet.</p>
        ) : (
          <ol className="max-h-80 space-y-2 overflow-y-auto pr-1">
            {events.map((ev) => (
              <li
                key={ev.id}
                className="rounded-lg border border-slate-200 bg-slate-50/70 p-2.5 text-xs"
              >
                <div className="flex items-center justify-between gap-2">
                  <span className="font-medium text-slate-800">
                    {formatEventTitle(ev.type)}
                  </span>
                  <span className="inline-flex items-center gap-1 text-[10px] text-slate-400">
                    <Clock className="h-3 w-3" />
                    {new Date(ev.at).toLocaleString([], {
                      month: "short",
                      day: "numeric",
                      hour: "2-digit",
                      minute: "2-digit",
                    })}
                  </span>
                </div>
                {Object.keys(ev.detail).length > 0 && (
                  <div className="mt-1 flex flex-wrap gap-1">
                    {Object.entries(ev.detail).map(([k, v]) => (
                      <Badge
                        key={k}
                        variant="neutral"
                        className="px-1.5 py-0 font-mono text-[10px]"
                      >
                        {k}: {String(v)}
                      </Badge>
                    ))}
                  </div>
                )}
              </li>
            ))}
          </ol>
        )}
      </div>
    </Card>
  );
}

