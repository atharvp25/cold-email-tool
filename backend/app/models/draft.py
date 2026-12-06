# Plain-English purpose:
# MongoDB Beanie Document for outreach drafts in `drafts`, tracking which verified
# fact IDs were used, shared connection type, approval state, and full revision history.

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from beanie import Document, PydanticObjectId
from pydantic import BaseModel, Field
from pymongo import ASCENDING, DESCENDING, IndexModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


DraftTone = Literal["professional", "warm", "concise", "ambitious"]
DraftTemplate = Literal[
    "initial_outreach",
    "follow_up",
    "thank_you_after_call",
    "meeting_request",
    "referral_request",
]
DraftStatus = Literal[
    "draft",
    "approved",
    "sent",
    "failed",
    "replied",
    "call_booked",
    "chat_done",
    "not_interested",
    "archived",
]


class DraftRevision(BaseModel):
    """Snapshot stored whenever a draft is generated, regenerated, or manually edited."""

    at: datetime = Field(default_factory=utc_now)
    reason: str
    subject: str
    body: str
    usedFactIds: list[str] = Field(default_factory=list)


class DraftDocument(Document):
    """Represents a cold-email draft and its lifecycle in `drafts`."""

    userId: PydanticObjectId
    personId: PydanticObjectId
    subject: str
    body: str
    cta: str = ""
    usedFactIds: list[str] = Field(default_factory=list)
    sharedConnection: str = ""
    sharedConnectionFactId: str | None = None
    generationMethod: Literal["llm", "template_fallback"] = "template_fallback"
    tone: DraftTone = "warm"
    template: DraftTemplate = "initial_outreach"
    status: DraftStatus = "draft"
    regenCount: int = 0
    resumeAttached: bool = False
    sentAt: datetime | None = None
    repliedAt: datetime | None = None
    deliveredTo: str | None = None
    history: list[DraftRevision] = Field(default_factory=list)
    createdAt: datetime = Field(default_factory=utc_now)
    updatedAt: datetime = Field(default_factory=utc_now)

    class Settings:
        name = "drafts"
        indexes = [
            IndexModel([("userId", ASCENDING), ("status", ASCENDING)], name="idx_drafts_user_status"),
            IndexModel([("personId", ASCENDING)], name="idx_drafts_person"),
            IndexModel([("updatedAt", DESCENDING)], name="idx_drafts_updated_at"),
        ]

