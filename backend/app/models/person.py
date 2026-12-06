# Plain-English purpose:
# MongoDB Beanie Document for startup founders in the `people` collection,
# storing public background facts, source links, and do-not-contact flags.

from __future__ import annotations

from datetime import datetime, timezone

from beanie import Document, PydanticObjectId
from pydantic import BaseModel, Field
from pymongo import ASCENDING, IndexModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class FounderBackground(BaseModel):
    """Verifiable education and prior employers mentioned on public pages."""

    education: list[str] = Field(default_factory=list)
    pastCompanies: list[str] = Field(default_factory=list)


class PersonDocument(Document):
    """Represents a startup founder in the `people` collection."""

    startupId: PydanticObjectId
    name: str
    role: str
    background: FounderBackground = Field(default_factory=FounderBackground)
    publicProfileUrl: str | None = None
    sourceUrl: str
    collectedAt: datetime = Field(default_factory=utc_now)
    doNotContact: bool = False
    trackerStage: str | None = None

    class Settings:
        name = "people"
        indexes = [
            IndexModel(
                [("startupId", ASCENDING), ("name", ASCENDING)],
                unique=True,
                name="idx_people_startup_name_unique",
            ),
            IndexModel([("startupId", ASCENDING)], name="idx_people_startup_id"),
            IndexModel([("doNotContact", ASCENDING)], name="idx_people_dnc"),
        ]

