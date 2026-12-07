# Plain-English purpose:
# Strict Pydantic schemas for Phase 6 outreach tracker (9 pipeline stages, audit trail
# timeline, follow-up reminders) and reply-rate / best-connection analytics.

from __future__ import annotations

from datetime import datetime
from typing import Any, Literal

from pydantic import BaseModel, Field

TrackerStage = Literal[
    "new",
    "drafted",
    "approved",
    "sent",
    "replied",
    "call_booked",
    "chat_done",
    "not_interested",
    "archived",
]

TRACKER_STAGES_ORDER: tuple[TrackerStage, ...] = (
    "new",
    "drafted",
    "approved",
    "sent",
    "replied",
    "call_booked",
    "chat_done",
    "not_interested",
    "archived",
)


class TrackerCardItem(BaseModel):
    """Single founder record tracked across the 9 Kanban stages."""

    personId: str
    founderName: str
    founderRole: str
    startupName: str
    startupDomain: str
    startupCity: str
    stage: TrackerStage
    draftId: str | None = None
    draftSubject: str | None = None
    sharedConnection: str = ""
    emailAddress: str | None = None
    emailStatus: str = "missing"
    latestNote: str | None = None
    nextReminderAt: datetime | None = None
    reminderOverdue: bool = False
    eventCount: int = 0
    sentAt: datetime | None = None
    repliedAt: datetime | None = None
    updatedAt: datetime


class TrackerListResponse(BaseModel):
    """Full pipeline state for `/tracker`."""

    stages: list[TrackerStage] = Field(default_factory=lambda: list(TRACKER_STAGES_ORDER))
    totalTracked: int
    dueRemindersCount: int
    items: list[TrackerCardItem] = Field(default_factory=list)


class UpdateTrackerStageRequest(BaseModel):
    """Manual stage transition request (including 'Mark replied')."""

    stage: TrackerStage
    note: str | None = None


class AuditEventItem(BaseModel):
    """Single immutable audit-trail event for a founder or draft."""

    id: str
    draftId: str | None = None
    personId: str | None = None
    type: str
    at: datetime
    detail: dict[str, Any] = Field(default_factory=dict)


class ConnectionPerformanceItem(BaseModel):
    """Reply-rate breakdown grouped by shared connection hook type."""

    connectionType: str
    sent: int
    replied: int
    replyRatePct: float


class AnalyticsSummaryResponse(BaseModel):
    """Analytics-lite metrics surfaced above the Kanban tracker."""

    totalTracked: int
    draftedCount: int
    approvedCount: int
    sentCount: int
    repliedCount: int
    callBookedCount: int
    replyRatePct: float
    dueRemindersCount: int
    bestConnectionType: str | None = None
    stageCounts: dict[str, int] = Field(default_factory=dict)
    connectionPerformance: list[ConnectionPerformanceItem] = Field(default_factory=list)

