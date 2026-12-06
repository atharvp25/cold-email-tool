# Plain-English purpose:
# MongoDB Beanie Document for Indian startups in the `startups` collection,
# deduplicated by normalized root `domain` and linked to an exact public `sourceUrl`.

from __future__ import annotations

from datetime import datetime, timezone

from beanie import Document
from pydantic import Field
from pymongo import ASCENDING, DESCENDING, IndexModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class StartupDocument(Document):
    """Represents a verified Indian product startup."""

    name: str
    website: str
    domain: str
    sector: list[str] = Field(default_factory=list)
    city: str
    stage: str
    teamSize: int | None = None
    description: str
    whyIWouldJoin: str
    hiringSignal: str | None = None
    sourceUrl: str
    sourceName: str = "Public Web"
    collectedAt: datetime = Field(default_factory=utc_now)

    class Settings:
        name = "startups"
        indexes = [
            IndexModel([("domain", ASCENDING)], unique=True, name="idx_startups_domain_unique"),
            IndexModel([("sector", ASCENDING)], name="idx_startups_sector"),
            IndexModel([("city", ASCENDING), ("stage", ASCENDING)], name="idx_startups_city_stage"),
            IndexModel([("collectedAt", DESCENDING)], name="idx_startups_collected_at"),
        ]

