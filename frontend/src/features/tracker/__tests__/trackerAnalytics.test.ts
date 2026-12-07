import { describe, expect, it } from "vitest";
import { STAGE_META, groupCardsByStage } from "@/features/tracker/TrackerPage";
import type { TrackerCardItem } from "@/types/api";

describe("Phase 6 Tracker Kanban grouping", () => {
  it("defines all 9 required pipeline stages in order", () => {
    expect(STAGE_META.map((s) => s.label)).toEqual([
      "New",
      "Drafted",
      "Approved",
      "Sent",
      "Replied",
      "Call booked",
      "Chat done",
      "Not interested",
      "Archived",
    ]);
  });

  it("groups founder cards cleanly into their Kanban stage columns", () => {
    const sample: TrackerCardItem[] = [
      {
        personId: "p1",
        founderName: "Santanu Mondal",
        founderRole: "Co-Founder",
        startupName: "Coulomb AI",
        startupDomain: "coulomb.ai",
        startupCity: "Bengaluru",
        stage: "sent",
        draftId: "d1",
        draftSubject: "Quick question",
        sharedConnection: "Sector · AI",
        emailAddress: "info@coulomb.ai",
        emailStatus: "public",
        latestNote: null,
        nextReminderAt: null,
        reminderOverdue: false,
        eventCount: 3,
        sentAt: "2026-12-06T10:00:00Z",
        repliedAt: null,
        updatedAt: "2026-12-06T10:00:00Z",
      },
      {
        personId: "p2",
        founderName: "Vansh Ramani",
        founderRole: "CTO",
        startupName: "RamAIn",
        startupDomain: "ramain.ai",
        startupCity: "Bengaluru",
        stage: "replied",
        draftId: "d2",
        draftSubject: "IIT Delhi / RamAIn",
        sharedConnection: "Shared alma mater · IIT Delhi",
        emailAddress: "founders@ramain.ai",
        emailStatus: "public",
        latestNote: "Replied with Calendly",
        nextReminderAt: null,
        reminderOverdue: false,
        eventCount: 4,
        sentAt: "2026-12-06T09:00:00Z",
        repliedAt: "2026-12-06T11:00:00Z",
        updatedAt: "2026-12-06T11:00:00Z",
      },
    ];

    const grouped = groupCardsByStage(sample);
    expect(grouped.sent).toHaveLength(1);
    expect(grouped.replied).toHaveLength(1);
    expect(grouped.archived).toHaveLength(0);
  });
});

