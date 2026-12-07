import {
  AlertTriangle,
  CheckCircle2,
  CheckCheck,
  ExternalLink,
  RefreshCw,
  Send,
  ShieldCheck,
} from "lucide-react";
import { useEffect, useRef, useState } from "react";
import { Link, useSearchParams } from "react-router-dom";
import { Badge } from "@/components/ui/badge";
import { Button } from "@/components/ui/button";
import { Card } from "@/components/ui/card";
import { Input } from "@/components/ui/input";
import {
  FactHighlightPreview,
  countDraftWords,
} from "@/features/drafts/FactHighlightPreview";
import { useDraftMutations, useDrafts } from "@/hooks/useDrafts";
import { cn } from "@/lib/utils";
import type { DraftDetailResponse, DraftTemplate, DraftTone } from "@/types/api";

const TEMPLATES: { value: DraftTemplate; label: string }[] = [
  { value: "initial_outreach", label: "Initial Outreach" },
  { value: "follow_up", label: "Follow-Up" },
  { value: "thank_you_after_call", label: "Thank-You After Call" },
  { value: "meeting_request", label: "Meeting Request" },
  { value: "referral_request", label: "Referral Request" },
];

const TONES: { value: DraftTone; label: string }[] = [
  { value: "warm", label: "Warm" },
  { value: "professional", label: "Professional" },
  { value: "concise", label: "Concise" },
  { value: "ambitious", label: "Ambitious" },
];

export function DraftsPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const targetPersonId = searchParams.get("personId");

  const { data, isLoading } = useDrafts();
  const {
    generateDrafts,
    editDraft,
    regenerateDraft,
    approveDraft,
    sendDraft,
    markSent,
  } = useDraftMutations();

  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [subject, setSubject] = useState("");
  const [body, setBody] = useState("");
  const [template, setTemplate] = useState<DraftTemplate>("initial_outreach");
  const [tone, setTone] = useState<DraftTone>("warm");
  const [resumeAttached, setResumeAttached] = useState(true);
  const [banner, setBanner] = useState<{
    tone: "ok" | "warn" | "err";
    text: string;
  } | null>(null);

  const autoTriggeredRef = useRef<string | null>(null);
  const items = data?.items ?? [];

  // Handle arriving from People drawer with `?personId=...`
  useEffect(() => {
    if (!targetPersonId || isLoading || !data) return;
    const existing = data.items.find((d) => d.personId === targetPersonId);
    if (existing) {
      setSelectedId(existing.id);
      setSearchParams({}, { replace: true });
      return;
    }
    if (autoTriggeredRef.current === targetPersonId) return;
    autoTriggeredRef.current = targetPersonId;

    generateDrafts
      .mutateAsync({
        personIds: [targetPersonId],
        template: "initial_outreach",
        tone: "warm",
        resumeAttached: true,
      })
      .then((res) => {
        if (res.drafts[0]) {
          setSelectedId(res.drafts[0].id);
          setBanner({
            tone: "ok",
            text: `Generated grounded draft for ${res.drafts[0].founderName} (${res.drafts[0].generationMethod === "llm" ? "LLM + Fact Validator" : "Template Fallback"}).`,
          });
        } else if (res.skippedReasons[0]) {
          setBanner({ tone: "err", text: res.skippedReasons[0] });
        }
        setSearchParams({}, { replace: true });
      })
      .catch((err) => {
        setBanner({
          tone: "err",
          text: err instanceof Error ? err.message : "Could not generate draft.",
        });
      });
  }, [targetPersonId, isLoading, data, generateDrafts, setSearchParams]);

  // Select first draft when list loads
  useEffect(() => {
    if (!selectedId && items.length > 0) {
      setSelectedId(items[0].id);
    }
  }, [items, selectedId]);

  const activeDraft: DraftDetailResponse | undefined =
    items.find((d) => d.id === selectedId) ?? items[0];

  // Sync editor inputs when switching active draft
  useEffect(() => {
    if (!activeDraft) return;
    setSubject(activeDraft.subject);
    setBody(activeDraft.body);
    setTemplate(activeDraft.template);
    setTone(activeDraft.tone);
    setResumeAttached(activeDraft.resumeAttached);
  }, [activeDraft?.id, activeDraft?.updatedAt]);

  // Keyboard shortcuts: Alt+ArrowDown / Alt+ArrowUp (next/prev draft), Alt+Enter (approve)
  useEffect(() => {
    const onKeyDown = (e: KeyboardEvent) => {
      if (!e.altKey || items.length === 0) return;
      const curIdx = items.findIndex((d) => d.id === activeDraft?.id);
      if (e.key === "ArrowDown") {
        e.preventDefault();
        const next = items[(curIdx + 1) % items.length];
        if (next) setSelectedId(next.id);
      } else if (e.key === "ArrowUp") {
        e.preventDefault();
        const prev = items[(curIdx - 1 + items.length) % items.length];
        if (prev) setSelectedId(prev.id);
      } else if (e.key === "Enter" && activeDraft && activeDraft.status === "draft") {
        e.preventDefault();
        approveDraft.mutate(activeDraft.id);
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [items, activeDraft, approveDraft]);

  const liveWordCount = countDraftWords(body);
  const isDirty =
    Boolean(activeDraft) &&
    (subject !== activeDraft.subject ||
      body !== activeDraft.body ||
      resumeAttached !== activeDraft.resumeAttached);

  const handleSaveEdits = async () => {
    if (!activeDraft) return;
    setBanner(null);
    try {
      await editDraft.mutateAsync({
        draftId: activeDraft.id,
        subject,
        body,
        resumeAttached,
      });
      setBanner({
        tone: "ok",
        text: "Saved edits. Approve the updated draft when ready to test-send.",
      });
    } catch (err) {
      setBanner({
        tone: "err",
        text: err instanceof Error ? err.message : "Failed to save draft.",
      });
    }
  };

  const handleRegenerate = async () => {
    if (!activeDraft) return;
    setBanner(null);
    try {
      const updated = await regenerateDraft.mutateAsync({
        draftId: activeDraft.id,
        template,
        tone,
      });
      setBanner({
        tone: "ok",
        text: `Regenerated (#${updated.regenCount}) via ${updated.generationMethod === "llm" ? "LLM + Fact Validator" : "Template Fallback"}.`,
      });
    } catch (err) {
      setBanner({
        tone: "err",
        text: err instanceof Error ? err.message : "Regeneration failed.",
      });
    }
  };

  const handleApprove = async () => {
    if (!activeDraft) return;
    setBanner(null);
    try {
      if (isDirty) {
        await editDraft.mutateAsync({
          draftId: activeDraft.id,
          subject,
          body,
          resumeAttached,
        });
      }
      await approveDraft.mutateAsync(activeDraft.id);
      setBanner({
        tone: "ok",
        text: "Draft approved! You can now test-send via SMTP or open the demo-safe Gmail link.",
      });
    } catch (err) {
      setBanner({
        tone: "err",
        text: err instanceof Error ? err.message : "Approval failed.",
      });
    }
  };

  const handleSendSmtp = async () => {
    if (!activeDraft) return;
    setBanner(null);
    try {
      const res = await sendDraft.mutateAsync(activeDraft.id);
      if (res.deliveryMethod === "smtp") {
        setBanner({
          tone: "ok",
          text: `Sent via SMTP -> redirected safely to ${res.actualRecipient} (never sent to ${res.intendedRecipient}).`,
        });
      } else {
        setBanner({
          tone: "warn",
          text: `Local SMTP (${res.smtpError || "port 1025 closed"}) unavailable — click 'Open in Gmail (Demo Safe)' -> ${res.actualRecipient}, then click 'Mark as Sent'.`,
        });
      }
    } catch (err) {
      setBanner({
        tone: "err",
        text: err instanceof Error ? err.message : "Send failed.",
      });
    }
  };

  const handleMarkSent = async () => {
    if (!activeDraft) return;
    setBanner(null);
    try {
      const updated = await markSent.mutateAsync(activeDraft.id);
      setBanner({
        tone: "ok",
        text: `Marked as sent (demo target: ${updated.demoRecipient}). Logged to audit trail & Tracker.`,
      });
    } catch (err) {
      setBanner({
        tone: "err",
        text: err instanceof Error ? err.message : "Could not mark as sent.",
      });
    }
  };

  return (
    <div className="space-y-4">
      {/* Visible Backend DEMO_MODE Redirection Banner */}
      <div className="flex flex-wrap items-center justify-between gap-3 rounded-xl border border-amber-200 bg-amber-50/90 px-4 py-3 text-xs text-amber-950">
        <div className="flex items-center gap-2.5">
          <ShieldCheck className="h-4 w-4 shrink-0 text-amber-700" />
          <span>
            <strong>DEMO_MODE enforced in backend:</strong> Every SMTP send and
            prefilled Gmail/Mail link redirects strictly to{" "}
            <code className="rounded bg-amber-100 px-1.5 py-0.5 font-mono font-semibold">
              {data?.testEmail || "TEST_EMAIL"}
            </code>{" "}
            — real founders never receive mail.
          </span>
        </div>
        <div className="flex items-center gap-3 font-medium">
          <span>
            Daily Cap: {data?.sentToday ?? 0} / {data?.dailySendCap ?? 20}
          </span>
          <span className="hidden text-amber-800 sm:inline">
            Shortcuts: <kbd className="rounded border bg-white px-1">Alt+↑/↓</kbd>{" "}
            nav · <kbd className="rounded border bg-white px-1">Alt+Enter</kbd>{" "}
            approve
          </span>
        </div>
      </div>

      {banner && (
        <div
          role="status"
          className={cn(
            "rounded-lg border px-4 py-2.5 text-xs font-medium",
            banner.tone === "ok"
              ? "border-teal-200 bg-teal-50 text-teal-900"
              : banner.tone === "warn"
                ? "border-amber-200 bg-amber-50 text-amber-900"
                : "border-rose-200 bg-rose-50 text-rose-800"
          )}
        >
          {banner.text}
        </div>
      )}

      {isLoading || generateDrafts.isPending ? (
        <div className="grid gap-5 xl:grid-cols-12">
          <div className="h-80 animate-pulse rounded-xl bg-slate-200/70 xl:col-span-3" />
          <div className="h-80 animate-pulse rounded-xl bg-slate-200/70 xl:col-span-5" />
          <div className="h-80 animate-pulse rounded-xl bg-slate-200/70 xl:col-span-4" />
        </div>
      ) : items.length === 0 ? (
        <Card className="p-12 text-center">
          <h2 className="text-base font-semibold text-slate-900">
            No outreach drafts yet
          </h2>
          <p className="mx-auto mt-1 max-w-md text-xs text-slate-600">
            Select one or more sendable Indian startup founders in the People table
            to generate concise, fact-validated outreach emails.
          </p>
          <Link to="/people" className="mt-4 inline-block">
            <Button>Browse Ranked Founders</Button>
          </Link>
        </Card>
      ) : (
        <div className="grid gap-5 xl:grid-cols-12">
          {/* Column 1: Draft Queue */}
          <Card className="max-h-[calc(100vh-11rem)] overflow-y-auto p-3 xl:col-span-3">
            <div className="mb-2 flex items-center justify-between px-2 py-1">
              <h2 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                Drafts ({items.length})
              </h2>
            </div>
            <ul className="space-y-1.5">
              {items.map((item) => {
                const selected = item.id === activeDraft?.id;
                return (
                  <li key={item.id}>
                    <button
                      type="button"
                      onClick={() => setSelectedId(item.id)}
                      className={cn(
                        "w-full rounded-lg border p-3 text-left text-xs transition-colors cursor-pointer",
                        selected
                          ? "border-teal-600 bg-teal-50/60"
                          : "border-slate-200 bg-white hover:bg-slate-50"
                      )}
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="truncate font-semibold text-slate-900">
                          {item.founderName}
                        </span>
                        <Badge
                          variant={
                            item.status === "sent"
                              ? "emerald"
                              : item.status === "approved"
                                ? "default"
                                : "neutral"
                          }
                        >
                          {item.status}
                        </Badge>
                      </div>
                      <div className="mt-0.5 truncate text-[11px] text-slate-500">
                        {item.startupName} · {item.startupCity}
                      </div>
                      <div className="mt-1.5 flex items-center justify-between text-[10px] text-slate-400">
                        <span>{item.wordCount}w</span>
                        <span>Regen #{item.regenCount}</span>
                      </div>
                    </button>
                  </li>
                );
              })}
            </ul>
          </Card>

          {/* Column 2: Scannable Draft Editor & Approval/Send Controls */}
          {activeDraft && (
            <Card className="space-y-4 p-5 xl:col-span-5">
              <div className="flex flex-wrap items-start justify-between gap-2 border-b border-slate-100 pb-3">
                <div>
                  <h2 className="text-base font-semibold text-slate-900">
                    {activeDraft.founderName} · {activeDraft.startupName}
                  </h2>
                  <p className="text-xs text-slate-500">
                    Intended:{" "}
                    <span className="font-mono text-slate-700">
                      {activeDraft.intendedEmail || "none"}
                    </span>{" "}
                    ({activeDraft.emailStatus}) ·{" "}
                    <span className="font-medium text-teal-800">
                      {activeDraft.generationMethod === "llm"
                        ? "LLM Grounded"
                        : "Deterministic Template"}
                    </span>
                  </p>
                </div>
                <Badge
                  variant={
                    activeDraft.status === "sent"
                      ? "emerald"
                      : activeDraft.status === "approved"
                        ? "default"
                        : "neutral"
                  }
                >
                  Status: {activeDraft.status}
                </Badge>
              </div>

              {/* Template & Tone + Regenerate */}
              <div className="grid grid-cols-1 gap-2.5 sm:grid-cols-12">
                <div className="sm:col-span-5">
                  <label
                    htmlFor="draft-template"
                    className="block text-[11px] font-medium text-slate-600"
                  >
                    Template
                  </label>
                  <select
                    id="draft-template"
                    value={template}
                    onChange={(e) =>
                      setTemplate(e.target.value as DraftTemplate)
                    }
                    className="mt-1 flex h-8.5 w-full rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-900 focus:outline-none focus:ring-2 focus:ring-teal-700"
                  >
                    {TEMPLATES.map((t) => (
                      <option key={t.value} value={t.value}>
                        {t.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="sm:col-span-4">
                  <label
                    htmlFor="draft-tone"
                    className="block text-[11px] font-medium text-slate-600"
                  >
                    Tone
                  </label>
                  <select
                    id="draft-tone"
                    value={tone}
                    onChange={(e) => setTone(e.target.value as DraftTone)}
                    className="mt-1 flex h-8.5 w-full rounded-lg border border-slate-200 bg-white px-2.5 text-xs text-slate-900 focus:outline-none focus:ring-2 focus:ring-teal-700"
                  >
                    {TONES.map((t) => (
                      <option key={t.value} value={t.value}>
                        {t.label}
                      </option>
                    ))}
                  </select>
                </div>

                <div className="flex items-end sm:col-span-3">
                  <Button
                    variant="secondary"
                    size="sm"
                    type="button"
                    disabled={regenerateDraft.isPending}
                    onClick={handleRegenerate}
                    className="h-8.5 w-full"
                  >
                    <RefreshCw
                      className={cn(
                        "h-3.5 w-3.5",
                        regenerateDraft.isPending && "animate-spin"
                      )}
                    />
                    Regen ({activeDraft.regenCount})
                  </Button>
                </div>
              </div>

              {/* Subject & Body */}
              <div className="space-y-3">
                <div>
                  <label
                    htmlFor="draft-subject"
                    className="block text-xs font-medium text-slate-700"
                  >
                    Subject Line
                  </label>
                  <Input
                    id="draft-subject"
                    value={subject}
                    onChange={(e) => setSubject(e.target.value)}
                    className="mt-1 text-sm font-medium"
                  />
                </div>

                <div>
                  <div className="flex items-center justify-between text-xs">
                    <label
                      htmlFor="draft-body"
                      className="font-medium text-slate-700"
                    >
                      Email Body
                    </label>
                    <span
                      className={cn(
                        "font-semibold tabular-nums",
                        liveWordCount > 120 ? "text-rose-600" : "text-slate-500"
                      )}
                    >
                      {liveWordCount} / 120 words
                    </span>
                  </div>
                  <textarea
                    id="draft-body"
                    rows={10}
                    value={body}
                    onChange={(e) => setBody(e.target.value)}
                    className="mt-1 w-full rounded-lg border border-slate-200 bg-white p-3 text-sm leading-relaxed text-slate-900 focus:outline-none focus:ring-2 focus:ring-teal-700"
                  />
                </div>

                <label className="flex cursor-pointer items-center gap-2 text-xs text-slate-700">
                  <input
                    type="checkbox"
                    checked={resumeAttached}
                    onChange={(e) => setResumeAttached(e.target.checked)}
                    className="h-4 w-4 rounded border-slate-300 accent-teal-700"
                  />
                  <span>
                    Attach CV reference{" "}
                    {activeDraft.resumeFilename
                      ? `(${activeDraft.resumeFilename})`
                      : "(upload CV in Profile to attach file)"}
                  </span>
                </label>
              </div>

              {/* Validator Status */}
              {activeDraft.validationPassed ? (
                <div className="flex items-center gap-2 rounded-lg border border-emerald-200 bg-emerald-50/70 px-3 py-2 text-xs text-emerald-900">
                  <CheckCircle2 className="h-4 w-4 shrink-0 text-emerald-700" />
                  <span>
                    Fact validator passed: all claims map to allowed fact IDs, &le;120
                    words, single connection, 15-20 min ask.
                  </span>
                </div>
              ) : (
                <div className="space-y-1 rounded-lg border border-amber-200 bg-amber-50 p-3 text-xs text-amber-900">
                  <div className="flex items-center gap-1.5 font-semibold">
                    <AlertTriangle className="h-4 w-4 text-amber-700" />
                    <span>Validator warnings on edited text:</span>
                  </div>
                  <ul className="list-disc space-y-0.5 pl-5">
                    {activeDraft.validationIssues.map((iss, idx) => (
                      <li key={idx}>{iss}</li>
                    ))}
                  </ul>
                </div>
              )}

              {/* Approval Gate & Safe Send Buttons */}
              <div className="flex flex-wrap items-center gap-2 border-t border-slate-100 pt-3">
                {isDirty && (
                  <Button
                    variant="outline"
                    size="sm"
                    type="button"
                    disabled={editDraft.isPending || liveWordCount > 120}
                    onClick={handleSaveEdits}
                  >
                    Save Edits
                  </Button>
                )}

                {activeDraft.status === "draft" && (
                  <Button
                    size="sm"
                    type="button"
                    disabled={approveDraft.isPending || liveWordCount > 120}
                    onClick={handleApprove}
                  >
                    <CheckCheck className="h-4 w-4" />
                    Approve Draft
                  </Button>
                )}

                {(activeDraft.status === "approved" ||
                  activeDraft.status === "sent") && (
                  <>
                    <Button
                      size="sm"
                      type="button"
                      disabled={sendDraft.isPending}
                      onClick={handleSendSmtp}
                    >
                      <Send className="h-3.5 w-3.5" />
                      {sendDraft.isPending
                        ? "Sending..."
                        : `Test Send (SMTP -> ${activeDraft.demoRecipient})`}
                    </Button>

                    <a
                      href={activeDraft.gmailComposeUrl}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex h-8 items-center gap-1.5 rounded-md border border-slate-200 bg-white px-3 text-xs font-medium text-slate-800 hover:bg-slate-50"
                    >
                      Open in Gmail (Demo Safe)
                      <ExternalLink className="h-3 w-3" />
                    </a>

                    {activeDraft.status !== "sent" && (
                      <Button
                        size="sm"
                        variant="secondary"
                        type="button"
                        disabled={markSent.isPending}
                        onClick={handleMarkSent}
                      >
                        Mark as Sent
                      </Button>
                    )}
                  </>
                )}
              </div>
            </Card>
          )}

          {/* Column 3: Highlighted Preview + Facts Used Panel */}
          {activeDraft && (
            <div className="xl:col-span-4">
              <FactHighlightPreview
                subject={subject}
                body={body}
                usedFacts={activeDraft.usedFacts}
                sharedConnection={activeDraft.sharedConnection}
                history={activeDraft.history}
              />
            </div>
          )}
        </div>
      )}
    </div>
  );
}
