# Plain-English purpose:
# MongoDB Beanie Document storing structured facts extracted from the student's CV
# (`fromResume`) and questionnaire (`fromAnswers`). Nothing is matched until `confirmed=True`.

from __future__ import annotations

from datetime import datetime, timezone
from typing import Literal

from beanie import Document, PydanticObjectId
from pydantic import BaseModel, Field
from pymongo import ASCENDING, IndexModel


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


FactSource = Literal["resume", "answers", "user_added"]


class FactItem(BaseModel):
    """Single atomic verifiable fact about the student."""

    id: str
    text: str
    source: FactSource
    removed: bool = False


class ResumeFacts(BaseModel):
    """Facts parsed strictly from the uploaded PDF/DOCX CV."""

    education: list[FactItem] = Field(default_factory=list)
    experience: list[FactItem] = Field(default_factory=list)
    projects: list[FactItem] = Field(default_factory=list)
    skills: list[FactItem] = Field(default_factory=list)
    awards: list[FactItem] = Field(default_factory=list)
    interests: list[FactItem] = Field(default_factory=list)


class AnswerFacts(BaseModel):
    """Facts entered directly by the student in the onboarding questionnaire."""

    targetRoles: list[FactItem] = Field(default_factory=list)
    sectors: list[FactItem] = Field(default_factory=list)
    cities: list[FactItem] = Field(default_factory=list)
    stagePref: FactItem | None = None
    hobbies: list[FactItem] = Field(default_factory=list)
    hometown: FactItem | None = None
    outsideCollege: list[FactItem] = Field(default_factory=list)


class ProfileDocument(Document):
    """Represents a user profile in the `profiles` collection."""

    userId: PydanticObjectId
    resumeFilename: str | None = None
    rawResumeText: str | None = None
    extractionMethod: Literal["llm", "heuristic", "manual"] | None = None
    extractionWarning: str | None = None
    confirmed: bool = False
    confirmedAt: datetime | None = None
    fromResume: ResumeFacts = Field(default_factory=ResumeFacts)
    fromAnswers: AnswerFacts = Field(default_factory=AnswerFacts)
    updatedAt: datetime = Field(default_factory=utc_now)

    class Settings:
        name = "profiles"
        indexes = [
            IndexModel([("userId", ASCENDING)], unique=True, name="idx_profiles_user_unique"),
        ]

