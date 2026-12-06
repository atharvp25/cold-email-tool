"""Exports all 8 MongoDB Beanie Document classes."""

from app.models.draft import DraftDocument, DraftRevision
from app.models.email_candidate import EmailCandidateDocument, EmailChecks
from app.models.event import EventDocument
from app.models.note import NoteDocument
from app.models.person import FounderBackground, PersonDocument
from app.models.profile import AnswerFacts, FactItem, ProfileDocument, ResumeFacts
from app.models.startup import StartupDocument
from app.models.user import ConsentFlags, UserDocument

ALL_DOCUMENT_MODELS = [
    UserDocument,
    ProfileDocument,
    StartupDocument,
    PersonDocument,
    EmailCandidateDocument,
    DraftDocument,
    EventDocument,
    NoteDocument,
]

__all__ = [
    "ALL_DOCUMENT_MODELS",
    "AnswerFacts",
    "ConsentFlags",
    "DraftDocument",
    "DraftRevision",
    "EmailCandidateDocument",
    "EmailChecks",
    "EventDocument",
    "FactItem",
    "FounderBackground",
    "NoteDocument",
    "PersonDocument",
    "ProfileDocument",
    "ResumeFacts",
    "StartupDocument",
    "UserDocument",
]
