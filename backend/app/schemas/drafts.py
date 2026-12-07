# Plain-English purpose:
# Strict Pydantic schemas for Phase 5 draft generation: allowed fact inventory,
# LLM output schema (`DraftLLMOutput`), edit/approval/regenerate payloads, and
# demo-safe send responses.

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models.draft import DraftRevision, DraftStatus, DraftTemplate, DraftTone


class AllowedFact(BaseModel):
    """Single verifiable fact passed into the draft generator and highlighted in UI."""

    id: str
    owner: Literal["student", "founder", "startup"]
    category: str
    text: str
    source: str


class DraftLLMOutput(BaseModel):
    """Strict structured output required from `llm.generate(prompt, DraftLLMOutput)`."""

    subject: str
    body: str
    usedFactIds: list[str] = Field(default_factory=list)
    sharedConnectionFactId: str
    cta: str


class GenerateDraftsRequest(BaseModel):
    """Single or bulk draft generation request from `/people` or `/drafts`."""

    personIds: list[str]
    template: DraftTemplate = "initial_outreach"
    tone: DraftTone = "warm"
    resumeAttached: bool = True


class RegenerateDraftRequest(BaseModel):
    """Options when regenerating a single draft."""

    template: DraftTemplate | None = None
    tone: DraftTone | None = None


class UpdateDraftRequest(BaseModel):
    """Manual edits to subject, body, or resume-attachment reference."""

    subject: str | None = None
    body: str | None = None
    resumeAttached: bool | None = None


class DraftDetailResponse(BaseModel):
    """Full draft payload with resolved facts, validation report, and safe compose links."""

    id: str
    personId: str
    founderName: str
    founderRole: str
    startupName: str
    startupDomain: str
    startupCity: str
    intendedEmail: str | None = None
    emailStatus: str = "missing"
    subject: str
    body: str
    cta: str
    wordCount: int
    usedFactIds: list[str]
    usedFacts: list[AllowedFact] = Field(default_factory=list)
    allowedFacts: list[AllowedFact] = Field(default_factory=list)
    sharedConnection: str
    sharedConnectionFactId: str | None = None
    generationMethod: Literal["llm", "template_fallback"]
    tone: DraftTone
    template: DraftTemplate
    status: DraftStatus
    regenCount: int
    resumeAttached: bool
    resumeFilename: str | None = None
    validationPassed: bool = True
    validationIssues: list[str] = Field(default_factory=list)
    gmailComposeUrl: str
    mailtoUrl: str
    demoRecipient: str
    demoMode: bool
    sentAt: datetime | None = None
    deliveredTo: str | None = None
    updatedAt: datetime
    history: list[DraftRevision] = Field(default_factory=list)


class DraftsListResponse(BaseModel):
    """List of drafts plus daily send cap counters and demo safety metadata."""

    demoMode: bool
    testEmail: str
    dailySendCap: int
    sentToday: int
    items: list[DraftDetailResponse]


class BulkGenerateResponse(BaseModel):
    """Summary returned by `POST /api/drafts/generate`."""

    generatedCount: int
    skippedCount: int
    skippedReasons: list[str] = Field(default_factory=list)
    drafts: list[DraftDetailResponse] = Field(default_factory=list)


class SendDraftResponse(BaseModel):
    """Result of sending or preparing a safe compose fallback for an approved draft."""

    draft: DraftDetailResponse
    deliveryMethod: Literal["smtp", "compose_fallback"]
    actualRecipient: str
    intendedRecipient: str
    demoMode: bool
    bannerNote: str
    gmailComposeUrl: str
    mailtoUrl: str
    sentToday: int
    dailySendCap: int
    smtpError: str | None = None

