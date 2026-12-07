# Plain-English purpose:
# Thin FastAPI router for Phase 6 Outreach Tracker: returns all tracked founders across
# 9 Kanban stages, updates manual stage transitions (including "Mark replied"), and
# exposes the immutable per-founder audit trail.

from __future__ import annotations

from datetime import datetime, timezone

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.security import verify_access_token
from app.db.mongo import ensure_demo_user
from app.models import (
    DraftDocument,
    EmailCandidateDocument,
    EventDocument,
    NoteDocument,
    PersonDocument,
    StartupDocument,
)
from app.schemas.tracker import (
    AuditEventItem,
    TrackerCardItem,
    TrackerListResponse,
    UpdateTrackerStageRequest,
)
from app.services.analytics import REPLIED_OR_LATER_STAGES, normalize_stage
from app.services.matching import select_best_email

router = APIRouter(
    prefix="/api/tracker",
    tags=["tracker"],
    dependencies=[Depends(verify_access_token)],
)

STAGE_TO_DRAFT_STATUS = {
    "new": "draft",
    "drafted": "draft",
    "approved": "approved",
    "sent": "sent",
    "replied": "replied",
    "call_booked": "call_booked",
    "chat_done": "chat_done",
    "not_interested": "not_interested",
    "archived": "archived",
}


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_oid(raw: str, label: str = "ID") -> PydanticObjectId:
    try:
        return PydanticObjectId(raw)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {label}: {raw!r}",
        ) from exc


async def build_tracker_items() -> list[TrackerCardItem]:
    """Assemble current tracked founder cards across drafts, notes, and explicit stages."""
    user = await ensure_demo_user()
    now = _utc_now()

    people = await PersonDocument.find_all().to_list()
    startups = {s.id: s for s in await StartupDocument.find_all().to_list() if s.id}
    drafts = await DraftDocument.find(DraftDocument.userId == user.id).sort("-updatedAt").to_list()
    notes = await NoteDocument.find_all().sort("-at").to_list()
    events = await EventDocument.find_all().to_list()
    emails = await EmailCandidateDocument.find_all().to_list()

    draft_by_person: dict[PydanticObjectId, DraftDocument] = {}
    for d in drafts:
        if d.personId not in draft_by_person:
            draft_by_person[d.personId] = d

    notes_by_person: dict[PydanticObjectId, list[NoteDocument]] = {}
    for n in notes:
        notes_by_person.setdefault(n.personId, []).append(n)

    event_count_by_person: dict[PydanticObjectId, int] = {}
    for ev in events:
        if ev.personId:
            event_count_by_person[ev.personId] = event_count_by_person.get(ev.personId, 0) + 1

    emails_by_person: dict[PydanticObjectId, list[EmailCandidateDocument]] = {}
    for em in emails:
        emails_by_person.setdefault(em.personId, []).append(em)

    cards: list[TrackerCardItem] = []
    for person in people:
        if person.id is None:
            continue
        draft = draft_by_person.get(person.id)
        p_notes = notes_by_person.get(person.id, [])
        if person.trackerStage is None and draft is None and not p_notes:
            continue

        startup = startups.get(person.startupId)
        if startup is None:
            continue

        stage = normalize_stage(person.trackerStage, draft.status if draft else None)
        best_email = select_best_email(emails_by_person.get(person.id, []))

        reminders = [n.reminderAt for n in p_notes if n.reminderAt is not None]
        next_rem = min(reminders) if reminders else None
        overdue = False
        if next_rem is not None:
            rem_cmp = next_rem if next_rem.tzinfo else next_rem.replace(tzinfo=timezone.utc)
            overdue = rem_cmp <= now

        updated_at = (
            draft.updatedAt
            if draft
            else (p_notes[0].at if p_notes else person.collectedAt)
        )

        cards.append(
            TrackerCardItem(
                personId=str(person.id),
                founderName=person.name,
                founderRole=person.role,
                startupName=startup.name,
                startupDomain=startup.domain,
                startupCity=startup.city,
                stage=stage,
                draftId=str(draft.id) if draft and draft.id else None,
                draftSubject=draft.subject if draft else None,
                sharedConnection=draft.sharedConnection if draft else "",
                emailAddress=best_email.address,
                emailStatus=best_email.status,
                latestNote=p_notes[0].text if p_notes else None,
                nextReminderAt=next_rem,
                reminderOverdue=overdue,
                eventCount=event_count_by_person.get(person.id, 0),
                sentAt=draft.sentAt if draft else None,
                repliedAt=draft.repliedAt if draft else None,
                updatedAt=updated_at,
            )
        )

    cards.sort(key=lambda c: c.updatedAt, reverse=True)
    return cards


@router.get("", response_model=TrackerListResponse)
async def get_tracker() -> TrackerListResponse:
    """Return all tracked founders across the 9 Kanban stages."""
    items = await build_tracker_items()
    due_count = sum(1 for c in items if c.reminderOverdue)
    return TrackerListResponse(
        totalTracked=len(items),
        dueRemindersCount=due_count,
        items=items,
    )


@router.patch("/{person_id}/stage", response_model=TrackerCardItem)
async def update_tracker_stage(
    person_id: str,
    payload: UpdateTrackerStageRequest,
) -> TrackerCardItem:
    """Manually move a founder to a new tracker stage (including 'Mark replied')."""
    oid = _parse_oid(person_id, "personId")
    person = await PersonDocument.get(oid)
    if person is None:
        raise HTTPException(status_code=404, detail="Founder not found.")

    user = await ensure_demo_user()
    draft = await DraftDocument.find_one(
        DraftDocument.userId == user.id,
        DraftDocument.personId == person.id,
    )
    prev_stage = normalize_stage(person.trackerStage, draft.status if draft else None)
    now = _utc_now()

    person.trackerStage = payload.stage
    await person.save()

    if draft is not None:
        mapped_status = STAGE_TO_DRAFT_STATUS.get(payload.stage)
        if mapped_status:
            draft.status = mapped_status  # type: ignore[assignment]
        if payload.stage == "sent" and draft.sentAt is None:
            draft.sentAt = now
        if payload.stage in REPLIED_OR_LATER_STAGES:
            if draft.sentAt is None:
                draft.sentAt = now
            if draft.repliedAt is None:
                draft.repliedAt = now
        draft.updatedAt = now
        await draft.save()

    if payload.note and payload.note.strip():
        await NoteDocument(
            personId=person.id,
            text=payload.note.strip(),
            at=now,
        ).insert()

    await EventDocument(
        draftId=draft.id if draft else None,
        personId=person.id,
        type="stage_changed",
        at=now,
        detail={
            "from": prev_stage,
            "to": payload.stage,
            "manual": True,
        },
    ).insert()

    cards = await build_tracker_items()
    updated = next((c for c in cards if c.personId == str(person.id)), None)
    if updated is None:
        raise HTTPException(status_code=404, detail="Updated tracker card unavailable.")
    return updated


@router.get("/{person_id}/events", response_model=list[AuditEventItem])
async def get_person_audit_trail(person_id: str) -> list[AuditEventItem]:
    """Return full chronological audit log for a founder and their drafts."""
    oid = _parse_oid(person_id, "personId")
    events = (
        await EventDocument.find(EventDocument.personId == oid)
        .sort("-at")
        .to_list()
    )
    return [
        AuditEventItem(
            id=str(e.id),
            draftId=str(e.draftId) if e.draftId else None,
            personId=str(e.personId) if e.personId else None,
            type=e.type,
            at=e.at,
            detail=e.detail,
        )
        for e in events
        if e.id is not None
    ]

