# Plain-English purpose:
# Strict Pydantic schemas for Phase 3 ranked founder rows, score breakdowns,
# connection badges, founder profile drawer payloads, and notes/do-not-contact actions.

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

ConnectionKind = Literal[
    "shared_college",
    "shared_company",
    "same_city",
    "hometown",
    "sector_fit",
    "stack_fit",
    "hiring_signal",
]


class ScoreBreakdownItem(BaseModel):
    """Single component of the 100-point deterministic match rubric."""

    key: str
    label: str
    points: int
    maxPoints: int
    reason: str


class ConnectionBadgeItem(BaseModel):
    """Explainable connection tag linking student facts to a founder/startup."""

    kind: ConnectionKind
    label: str
    factId: str | None = None


class EmailBadgeSummary(BaseModel):
    """Best known email candidate status surfaced on the People table & drawer."""

    address: str | None = None
    status: str = "missing"
    method: str | None = None
    emailType: str | None = None
    usable: bool = False


class RankedPersonRow(BaseModel):
    """Table row returned by `GET /api/people`."""

    rank: int
    personId: str
    name: str
    role: str
    startupId: str
    startupName: str
    startupDomain: str
    startupWebsite: str
    sector: list[str]
    city: str
    stage: str
    teamSize: int | None = None
    hiringSignal: str | None = None
    doNotContact: bool = False
    sendable: bool = False
    trackerStage: str | None = None
    email: EmailBadgeSummary
    topSharedConnection: ConnectionBadgeItem | None = None
    extraConnectionCount: int = 0
    connections: list[ConnectionBadgeItem] = Field(default_factory=list)
    score: int = 0
    reason: str = ""
    breakdown: list[ScoreBreakdownItem] = Field(default_factory=list)


class PeopleFilterOptions(BaseModel):
    """Distinct filter values computed from the current startup index."""

    sectors: list[str] = Field(default_factory=list)
    cities: list[str] = Field(default_factory=list)
    stages: list[str] = Field(default_factory=list)


class PeopleListResponse(BaseModel):
    """Full response for `GET /api/people`."""

    profileConfirmed: bool
    totalFounders: int
    sendableCount: int
    filteredCount: int
    filterOptions: PeopleFilterOptions
    items: list[RankedPersonRow]


class NoteItemResponse(BaseModel):
    """Founder note item displayed in the profile drawer."""

    id: str
    personId: str
    text: str
    at: datetime
    reminderAt: datetime | None = None


class DraftBriefItem(BaseModel):
    """Compact draft summary displayed inside the founder profile drawer."""

    id: str
    subject: str
    status: str
    template: str
    tone: str
    regenCount: int
    updatedAt: datetime


class PersonDetailResponse(BaseModel):
    """Complete founder drawer payload returned by `GET /api/people/{person_id}`."""

    row: RankedPersonRow
    startupDescription: str
    whyIWouldJoin: str
    founderEducation: list[str] = Field(default_factory=list)
    founderPastCompanies: list[str] = Field(default_factory=list)
    startupSourceUrl: str
    startupSourceName: str
    founderSourceUrl: str
    collectedAt: datetime
    emailCandidates: list[EmailBadgeSummary] = Field(default_factory=list)
    notes: list[NoteItemResponse] = Field(default_factory=list)
    drafts: list[DraftBriefItem] = Field(default_factory=list)


class DoNotContactRequest(BaseModel):
    """Toggle `doNotContact` flag on a founder."""

    doNotContact: bool


class CreateNoteRequest(BaseModel):
    """Create a note with optional follow-up reminder timestamp."""

    text: str
    reminderAt: datetime | None = None


class TrackerQuickAddRequest(BaseModel):
    """Add or update manual tracker stage on a founder."""

    stage: str = "new"
