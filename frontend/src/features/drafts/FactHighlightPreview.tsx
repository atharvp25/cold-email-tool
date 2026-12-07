import { ExternalLink, Sparkles } from "lucide-react";
import { useMemo, useState } from "react";
import { Badge } from "@/components/ui/badge";
import { Card } from "@/components/ui/card";
import { cn } from "@/lib/utils";
import type { AllowedFact, DraftRevision } from "@/types/api";

const STOPWORDS = new Set([
  "about",
  "after",
  "around",
  "based",
  "build",
  "building",
  "built",
  "company",
  "early",
  "engineer",
  "engineering",
  "from",
  "india",
  "indian",
  "intern",
  "into",
  "stage",
  "startup",
  "student",
  "their",
  "using",
  "with",
  "work",
  "worked",
]);

export interface HighlightSegment {
  text: string;
  factIds: string[];
}

export function countDraftWords(body: string): number {
  return body
    .trim()
    .split(/\s+/)
    .filter(Boolean).length;
}

export function extractTermsForFact(fact: AllowedFact): string[] {
  const cleaned = fact.text.replace(/[()[\],.;:/|]+/g, " ");
  const rawTokens = cleaned.split(/\s+/).filter(Boolean);
  const terms: string[] = [];

  for (const tok of rawTokens) {
    const low = tok.toLowerCase();
    if (tok.length >= 4 && !STOPWORDS.has(low)) {
      terms.push(tok);
    } else if (/^(AI|ML|UI|UX|IIT|NIT|BITS|IIIT|ISB|CMU|MIT|AWS|GCP|SQL|LLM|RAG|API)$/i.test(tok)) {
      terms.push(tok);
    }
  }
  return Array.from(new Set(terms));
}

export function buildHighlightedSegments(
  body: string,
  usedFacts: AllowedFact[]
): HighlightSegment[] {
  if (!body || usedFacts.length === 0) {
    return [{ text: body, factIds: [] }];
  }

  const termToFactIds = new Map<string, string[]>();
  for (const fact of usedFacts) {
    for (const term of extractTermsForFact(fact)) {
      const key = term.toLowerCase();
      const existing = termToFactIds.get(key) ?? [];
      if (!existing.includes(fact.id)) {
        existing.push(fact.id);
      }
      termToFactIds.set(key, existing);
    }
  }

  const allTerms = Array.from(termToFactIds.keys()).sort(
    (a, b) => b.length - a.length
  );
  if (allTerms.length === 0) {
    return [{ text: body, factIds: [] }];
  }

  const escaped = allTerms.map((t) =>
    t.replace(/[.*+?^${}()|[\]\\]/g, "\\$&")
  );
  const pattern = new RegExp(`(\\b(?:${escaped.join("|")})\\b)`, "gi");
  const parts = body.split(pattern);

  return parts
    .filter((p) => p.length > 0)
    .map((part) => {
      const matchedIds = termToFactIds.get(part.toLowerCase()) ?? [];
      return { text: part, factIds: matchedIds };
    });
}

interface FactHighlightPreviewProps {
  subject: string;
  body: string;
  usedFacts: AllowedFact[];
  sharedConnection: string;
  history: DraftRevision[];
}

export function FactHighlightPreview({
  subject,
  body,
  usedFacts,
  sharedConnection,
  history,
}: FactHighlightPreviewProps) {
  const [hoveredFactId, setHoveredFactId] = useState<string | null>(null);

  const segments = useMemo(
    () => buildHighlightedSegments(body, usedFacts),
    [body, usedFacts]
  );

  return (
    <Card className="max-h-[calc(100vh-11rem)] space-y-5 overflow-y-auto p-5">
      {/* Live Highlighted Email Preview */}
      <div className="space-y-2.5">
        <div className="flex items-center justify-between">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Grounded Preview (Facts Highlighted)
          </h3>
          {sharedConnection && (
            <Badge variant="indigo" className="max-w-[180px] truncate">
              {sharedConnection}
            </Badge>
          )}
        </div>

        <div className="rounded-xl border border-slate-200 bg-slate-50/70 p-4 text-xs leading-relaxed text-slate-800">
          <div className="border-b border-slate-200 pb-2 font-semibold text-slate-900">
            Subject: {subject || "(No subject)"}
          </div>
          <div className="mt-3 whitespace-pre-wrap leading-6">
            {segments.map((seg, idx) => {
              if (seg.factIds.length === 0) {
                return <span key={idx}>{seg.text}</span>;
              }
              const isFocused =
                hoveredFactId !== null && seg.factIds.includes(hoveredFactId);
              return (
                <mark
                  key={idx}
                  title={`Grounded in: ${seg.factIds.join(", ")}`}
                  className={cn(
                    "rounded px-1 py-0.5 font-medium transition-colors",
                    isFocused
                      ? "bg-teal-600 text-white"
                      : "bg-teal-100/80 text-teal-950"
                  )}
                >
                  {seg.text}
                </mark>
              );
            })}
          </div>
        </div>
      </div>

      {/* Facts Used Panel */}
      <div className="space-y-2.5 border-t border-slate-100 pt-4">
        <div className="flex items-center justify-between">
          <h3 className="flex items-center gap-1.5 text-xs font-semibold uppercase tracking-wider text-slate-500">
            <Sparkles className="h-3.5 w-3.5 text-teal-700" />
            Facts Used ({usedFacts.length})
          </h3>
          <span className="text-[11px] text-slate-400">Hover to spotlight</span>
        </div>

        {usedFacts.length === 0 ? (
          <p className="text-xs text-slate-400">No fact IDs linked.</p>
        ) : (
          <ul className="space-y-2">
            {usedFacts.map((fact) => {
              const isUrl = fact.source.startsWith("http");
              const active = hoveredFactId === fact.id;
              return (
                <li
                  key={fact.id}
                  onMouseEnter={() => setHoveredFactId(fact.id)}
                  onMouseLeave={() => setHoveredFactId(null)}
                  className={cn(
                    "rounded-lg border p-2.5 text-xs transition-colors",
                    active
                      ? "border-teal-600 bg-teal-50/70"
                      : "border-slate-200 bg-white"
                  )}
                >
                  <div className="flex items-center justify-between gap-2">
                    <code className="rounded bg-slate-100 px-1.5 py-0.5 text-[10px] font-semibold text-slate-700">
                      {fact.id}
                    </code>
                    <Badge
                      variant={fact.owner === "student" ? "default" : "neutral"}
                      className="px-1.5 py-0 text-[10px]"
                    >
                      {fact.owner === "student"
                        ? `Your ${fact.source}`
                        : `${fact.owner} source`}
                    </Badge>
                  </div>
                  <p className="mt-1.5 text-slate-800">{fact.text}</p>
                  {isUrl && (
                    <a
                      href={fact.source}
                      target="_blank"
                      rel="noreferrer"
                      className="mt-1 inline-flex items-center gap-1 text-[11px] font-medium text-teal-700 hover:underline"
                    >
                      Verify on public page
                      <ExternalLink className="h-3 w-3" />
                    </a>
                  )}
                </li>
              );
            })}
          </ul>
        )}
      </div>

      {/* Revision History */}
      {history.length > 0 && (
        <div className="space-y-2 border-t border-slate-100 pt-4">
          <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
            Revision History ({history.length})
          </h3>
          <ul className="space-y-1.5 text-[11px] text-slate-600">
            {[...history].reverse().map((rev, i) => (
              <li
                key={`${rev.at}-${i}`}
                className="flex items-center justify-between rounded border border-slate-100 bg-slate-50 px-2.5 py-1.5"
              >
                <span className="font-medium text-slate-700">{rev.reason}</span>
                <span className="text-slate-400">
                  {new Date(rev.at).toLocaleTimeString([], {
                    hour: "2-digit",
                    minute: "2-digit",
                  })}
                </span>
              </li>
            ))}
          </ul>
        </div>
      )}
    </Card>
  );
}

