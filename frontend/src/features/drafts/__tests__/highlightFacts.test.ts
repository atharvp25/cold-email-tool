import { describe, expect, it } from "vitest";
import {
  buildHighlightedSegments,
  countDraftWords,
} from "@/features/drafts/FactHighlightPreview";
import type { AllowedFact } from "@/types/api";

describe("Phase 5 FactHighlightPreview helpers", () => {
  const facts: AllowedFact[] = [
    {
      id: "res_edu_1",
      owner: "student",
      category: "education",
      text: "B.Tech CSE, IIT Delhi",
      source: "resume",
    },
    {
      id: "stp_desc",
      owner: "startup",
      category: "startup_description",
      text: "Autonomous voice agents for customer workflows",
      source: "https://bolna.ai",
    },
  ];

  it("highlights tokens matching cited fact IDs", () => {
    const body =
      "Hi Maitreya, loved exploring your autonomous voice agents while studying at IIT Delhi.";
    const segments = buildHighlightedSegments(body, facts);
    const highlighted = segments.filter((s) => s.factIds.length > 0);

    expect(highlighted.some((s) => s.factIds.includes("res_edu_1"))).toBe(true);
    expect(highlighted.some((s) => s.factIds.includes("stp_desc"))).toBe(true);
  });

  it("counts words accurately for the 120-word validator cap", () => {
    expect(countDraftWords("Hi Vansh,\n\nQuick 15-minute chat?\n\nThanks,")).toBe(6);
  });
});

