import { describe, expect, it } from "vitest";
import { formatEmailBadgeLabel } from "@/components/badges/EmailStatusBadge";
import { countActiveFilters } from "@/features/people/PeopleFilters";
import { sortPeopleRows } from "@/features/people/PeoplePage";
import type { RankedPersonRow } from "@/types/api";

const SAMPLE_ROWS: RankedPersonRow[] = [
  {
    rank: 2,
    personId: "p2",
    name: "Zoya Rao",
    role: "Founder",
    startupId: "s2",
    startupName: "BetaStack",
    startupDomain: "betastack.in",
    startupWebsite: "https://betastack.in",
    sector: ["AI"],
    city: "Mumbai",
    stage: "Seed",
    teamSize: 10,
    hiringSignal: null,
    doNotContact: false,
    sendable: true,
    trackerStage: null,
    email: {
      address: "hello@betastack.in",
      status: "public",
      method: "public_page",
      emailType: "generic_inbox",
      usable: true,
    },
    topSharedConnection: null,
    extraConnectionCount: 0,
    connections: [],
    score: 72,
    reason: "Direct sector overlap: AI",
    breakdown: [],
  },
  {
    rank: 1,
    personId: "p1",
    name: "Aarav Shah",
    role: "CTO",
    startupId: "s1",
    startupName: "AlphaDev",
    startupDomain: "alphadev.io",
    startupWebsite: "https://alphadev.io",
    sector: ["Developer Tools"],
    city: "Bengaluru",
    stage: "Pre-Seed",
    teamSize: 6,
    hiringSignal: "Hiring",
    doNotContact: false,
    sendable: true,
    trackerStage: null,
    email: {
      address: "aarav@alphadev.io",
      status: "guessed_mx_ok",
      method: "pattern_guess",
      emailType: null,
      usable: true,
    },
    topSharedConnection: null,
    extraConnectionCount: 0,
    connections: [],
    score: 91,
    reason: "Shared college: IIT Delhi",
    breakdown: [],
  },
];

describe("Phase 3 People table & badge logic", () => {
  it("never labels a pattern guess as verified", () => {
    expect(formatEmailBadgeLabel(SAMPLE_ROWS[1].email)).toBe(
      "Pattern Guess · MX OK"
    );
    expect(formatEmailBadgeLabel(SAMPLE_ROWS[0].email)).toBe("Public · Inbox");
  });

  it("sorts founder rows deterministically by rank and name", () => {
    const byRank = sortPeopleRows(SAMPLE_ROWS, "rank", true);
    expect(byRank[0].personId).toBe("p1");

    const byNameDesc = sortPeopleRows(SAMPLE_ROWS, "name", false);
    expect(byNameDesc[0].name).toBe("Zoya Rao");
  });

  it("counts active People filters accurately", () => {
    expect(countActiveFilters({ minScore: 0, sendableOnly: false })).toBe(0);
    expect(
      countActiveFilters({
        sector: "AI",
        city: "Bengaluru",
        minScore: 60,
        sendableOnly: true,
      })
    ).toBe(4);
  });
});
