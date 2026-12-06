# Plain-English purpose:
# MongoDB Beanie Document for immutable audit-trail events in `events`
# (draft creation, edits, approvals, demo-redirected sends, and tracker stage updates).

from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from beanie import Document, PydanticObjectId
from pydantic import Field
from pymongo import ASCENDING, DESCENDING, IndexModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class EventDocument(Document):
    """Represents an audit log entry in the `events` collection."""

    draftId: PydanticObjectId | None = None
    personId: PydanticObjectId | None = None
    type: str
    at: datetime = Field(default_factory=utc_now)
    detail: dict[str, Any] = Field(default_factory=dict)

    class Settings:
        name = "events"
        indexes = [
            IndexModel([("draftId", ASCENDING), ("at", DESCENDING)], name="idx_events_draft_at"),
            IndexModel([("personId", ASCENDING), ("at", DESCENDING)], name="idx_events_person_at"),
            IndexModel([("type", ASCENDING)], name="idx_events_type"),
        ]

