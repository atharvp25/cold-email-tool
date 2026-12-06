# Plain-English purpose:
# MongoDB Beanie Document for user notes and follow-up reminders in `notes`.

from __future__ import annotations

from datetime import datetime, timezone

from beanie import Document, PydanticObjectId
from pydantic import Field
from pymongo import ASCENDING, DESCENDING, IndexModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class NoteDocument(Document):
    """Represents a note or reminder attached to a founder in `notes`."""

    personId: PydanticObjectId
    text: str
    at: datetime = Field(default_factory=utc_now)
    reminderAt: datetime | None = None

    class Settings:
        name = "notes"
        indexes = [
            IndexModel([("personId", ASCENDING), ("at", DESCENDING)], name="idx_notes_person_at"),
            IndexModel([("reminderAt", ASCENDING)], name="idx_notes_reminder_at"),
        ]

