# Plain-English purpose:
# MongoDB Beanie Document for founder email candidates in `emailCandidates`.
# Distinguishes published `public_page` addresses from `pattern_guess` addresses
# and never marks a pattern guess as verified without an explicit check.

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from beanie import Document, PydanticObjectId
from pydantic import BaseModel, Field
from pymongo import ASCENDING, IndexModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


EmailMethod = Literal["public_page", "pattern_guess"]
EmailType = Literal["generic_inbox", "founder_personal", "team_personal"]
EmailStatus = Literal[
    "public",
    "smtp_verified",
    "catch_all",
    "guessed_mx_ok",
    "invalid",
    "unknown",
]


class EmailChecks(BaseModel):
    """Technical check results recorded for an email candidate."""

    syntax: bool = False
    mx: bool | None = None
    smtp: bool | None = None
    catchAll: bool | None = None


class EmailCandidateDocument(Document):
    """Represents a candidate email address for a founder in `emailCandidates`."""

    personId: PydanticObjectId
    address: str
    emailType: EmailType | None = None
    patternLabel: str | None = None
    method: EmailMethod
    checks: EmailChecks = Field(default_factory=EmailChecks)
    status: EmailStatus = "unknown"
    checkedAt: datetime = Field(default_factory=utc_now)

    class Settings:
        name = "emailCandidates"
        indexes = [
            IndexModel(
                [("personId", ASCENDING), ("address", ASCENDING)],
                unique=True,
                name="idx_email_person_addr_unique",
            ),
            IndexModel(
                [("personId", ASCENDING), ("status", ASCENDING)],
                name="idx_email_person_status",
            ),
        ]

