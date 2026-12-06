# Plain-English purpose:
# MongoDB Beanie Document for the single demo student user and consent flags.

from __future__ import annotations

from datetime import datetime, timezone

from beanie import Document
from pydantic import BaseModel, Field
from pymongo import ASCENDING, IndexModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


class ConsentFlags(BaseModel):
    """Explicit user acknowledgements for CV storage and demo-mode email redirection."""

    storeResume: bool = True
    demoRedirectAck: bool = True
    publicDataOnly: bool = True


class UserDocument(Document):
    """Represents a user in the `users` collection."""

    name: str = "Demo Student"
    email: str = "student@firstnote.local"
    consentFlags: ConsentFlags = Field(default_factory=ConsentFlags)
    createdAt: datetime = Field(default_factory=utc_now)
    updatedAt: datetime = Field(default_factory=utc_now)

    class Settings:
        name = "users"
        indexes = [
            IndexModel([("email", ASCENDING)], unique=True, name="idx_users_email_unique"),
        ]

