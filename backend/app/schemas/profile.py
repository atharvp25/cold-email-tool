# Plain-English purpose:
# Strict Pydantic schemas for Phase 2 CV extraction (LLM output), student questionnaire
# input, individual fact editing/addition, and separated profile responses.

from __future__ import annotations

from datetime import datetime
from typing import Literal

from pydantic import BaseModel, Field

from app.models.profile import AnswerFacts, FactItem, ResumeFacts


class ResumeLLMOutput(BaseModel):
    """Strict structured schema requested from `llm.generate(prompt, schema)` for CVs."""

    education: list[str] = Field(default_factory=list)
    experience: list[str] = Field(default_factory=list)
    projects: list[str] = Field(default_factory=list)
    skills: list[str] = Field(default_factory=list)
    awards: list[str] = Field(default_factory=list)
    interests: list[str] = Field(default_factory=list)


class QuestionnaireInput(BaseModel):
    """Short background questionnaire submitted alongside or after CV upload."""

    targetRoles: list[str] = Field(default_factory=list)
    sectors: list[str] = Field(default_factory=list)
    cities: list[str] = Field(default_factory=list)
    stagePref: str | None = None
    hobbies: list[str] = Field(default_factory=list)
    hometown: str | None = None
    outsideCollege: list[str] = Field(default_factory=list)


ResumeCategory = Literal[
    "education",
    "experience",
    "projects",
    "skills",
    "awards",
    "interests",
]

AnswerCategory = Literal[
    "targetRoles",
    "sectors",
    "cities",
    "stagePref",
    "hobbies",
    "hometown",
    "outsideCollege",
]


class AddFactRequest(BaseModel):
    """Payload to add a custom user-authored fact to either CV or questionnaire section."""

    section: Literal["fromResume", "fromAnswers"]
    category: str
    text: str


class UpdateFactRequest(BaseModel):
    """Payload to edit fact text or soft-remove/restore an individual fact."""

    text: str | None = None
    removed: bool | None = None


class ProfileResponse(BaseModel):
    """Full profile payload powering the 'What we understood' review screen."""

    exists: bool
    resumeFilename: str | None = None
    hasResumeText: bool = False
    extractionMethod: Literal["llm", "heuristic", "manual"] | None = None
    extractionWarning: str | None = None
    confirmed: bool = False
    confirmedAt: datetime | None = None
    fromResume: ResumeFacts = Field(default_factory=ResumeFacts)
    fromAnswers: AnswerFacts = Field(default_factory=AnswerFacts)
    availableSamples: list[str] = Field(default_factory=list)
    activeFactCount: int = 0


def count_active_facts(from_resume: ResumeFacts, from_answers: AnswerFacts) -> int:
    """Count non-removed facts across both CV and questionnaire sections."""
    items: list[FactItem] = []
    for lst in (
        from_resume.education,
        from_resume.experience,
        from_resume.projects,
        from_resume.skills,
        from_resume.awards,
        from_resume.interests,
        from_answers.targetRoles,
        from_answers.sectors,
        from_answers.cities,
        from_answers.hobbies,
        from_answers.outsideCollege,
    ):
        items.extend(lst)
    if from_answers.stagePref:
        items.append(from_answers.stagePref)
    if from_answers.hometown:
        items.append(from_answers.hometown)
    return sum(1 for f in items if not f.removed and f.text.strip())
