# Plain-English purpose:
# Thin FastAPI router for Phase 3: serves deterministically ranked founders with
# multi-criteria filtering, full founder/startup drawer details, notes with optional
# reminders, quick tracker staging, and `doNotContact` enforcement.

from __future__ import annotations

from datetime import datetime, timezone

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, Query, status

from app.core.security import verify_access_token
from app.db.mongo import ensure_demo_user
from app.models import (
    DraftDocument,
    EmailCandidateDocument,
    EventDocument,
    NoteDocument,
    PersonDocument,
    ProfileDocument,
    StartupDocument,
)
from app.schemas.people import (
    CreateNoteRequest,
    DoNotContactRequest,
    DraftBriefItem,
    EmailBadgeSummary,
    NoteItemResponse,
    PeopleFilterOptions,
    PeopleListResponse,
    PersonDetailResponse,
    RankedPersonRow,
    TrackerQuickAddRequest,
)
from app.services.matching import USABLE_EMAIL_STATUSES, score_founder_match

router = APIRouter(
    prefix="/api/people",
    tags=["people"],
    dependencies=[Depends(verify_access_token)],
)


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _parse_object_id(raw_id: str, label: str = "ID") -> PydanticObjectId:
    try:
        return PydanticObjectId(raw_id)
    except Exception as exc:  # noqa: BLE001
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Invalid {label}: {raw_id!r}",
        ) from exc


async def _build_ranked_rows(
    profile: ProfileDocument | None,
) -> tuple[list[RankedPersonRow], PeopleFilterOptions]:
    startups = await StartupDocument.find_all().to_list()
    people = await PersonDocument.find_all().to_list()
    all_emails = await EmailCandidateDocument.find_all().to_list()

    startup_map = {s.id: s for s in startups if s.id is not None}
    emails_by_person: dict[PydanticObjectId, list[EmailCandidateDocument]] = {}
    for cand in all_emails:
        emails_by_person.setdefault(cand.personId, []).append(cand)

    sectors_set: set[str] = set()
    cities_set: set[str] = set()
    stages_set: set[str] = set()
    for st in startups:
        sectors_set.update(st.sector)
        if st.city:
            cities_set.add(st.city)
        if st.stage:
            stages_set.add(st.stage)

    raw_rows: list[RankedPersonRow] = []
    for person in people:
        if person.id is None:
            continue
        startup = startup_map.get(person.startupId)
        if startup is None or startup.id is None:
            continue
        person_emails = emails_by_person.get(person.id, [])
        match = score_founder_match(profile, startup, person, person_emails)
        top_conn = match.connections[0] if match.connections else None
        extra_count = max(0, len(match.connections) - 1)

        raw_rows.append(
            RankedPersonRow(
                rank=0,
                personId=str(person.id),
                name=person.name,
                role=person.role,
                startupId=str(startup.id),
                startupName=startup.name,
                startupDomain=startup.domain,
                startupWebsite=startup.website,
                sector=startup.sector,
                city=startup.city,
                stage=startup.stage,
                teamSize=startup.teamSize,
                hiringSignal=startup.hiringSignal,
                doNotContact=person.doNotContact,
                sendable=match.sendable,
                trackerStage=person.trackerStage,
                email=match.email_summary,
                topSharedConnection=top_conn,
                extraConnectionCount=extra_count,
                connections=match.connections,
                score=match.score,
                reason=match.reason,
                breakdown=match.breakdown,
            )
        )

    # Sort deterministically: sendable/non-DNC friendliness + score desc + name asc
    raw_rows.sort(
        key=lambda r: (
            0 if not r.doNotContact else 1,
            -r.score,
            0 if r.sendable else 1,
            r.startupName.lower(),
            r.name.lower(),
        )
    )
    for idx, row in enumerate(raw_rows, start=1):
        row.rank = idx

    options = PeopleFilterOptions(
        sectors=sorted(sectors_set),
        cities=sorted(cities_set),
        stages=sorted(stages_set),
    )
    return raw_rows, options


@router.get("", response_model=PeopleListResponse)
async def list_ranked_people(
    sector: str | None = Query(default=None),
    city: str | None = Query(default=None),
    stage: str | None = Query(default=None),
    min_score: int = Query(default=0, alias="minScore", ge=0, le=100),
    email_status: str | None = Query(default=None, alias="emailStatus"),
    connection_type: str | None = Query(default=None, alias="connectionType"),
    sendable_only: bool = Query(default=False, alias="sendableOnly"),
    q: str | None = Query(default=None),
) -> PeopleListResponse:
    """Return deterministically ranked founders with explainable score breakdowns."""
    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    confirmed = bool(profile and profile.confirmed)

    all_rows, options = await _build_ranked_rows(profile if confirmed else None)
    sendable_total = sum(1 for r in all_rows if r.sendable)

    filtered: list[RankedPersonRow] = []
    q_low = (q or "").strip().lower()
    for row in all_rows:
        if sendable_only and not row.sendable:
            continue
        if sector and not any(s.lower() == sector.lower() for s in row.sector):
            continue
        if city and row.city.lower() != city.lower():
            continue
        if stage and row.stage.lower() != stage.lower():
            continue
        if confirmed and row.score < min_score:
            continue
        if email_status:
            if email_status == "usable" and not row.email.usable:
                continue
            elif email_status != "usable" and row.email.status != email_status:
                continue
        if connection_type and not any(c.kind == connection_type for c in row.connections):
            continue
        if q_low:
            haystack = " ".join(
                [
                    row.name,
                    row.role,
                    row.startupName,
                    row.startupDomain,
                    row.city,
                    " ".join(row.sector),
                    row.reason,
                    " ".join(c.label for c in row.connections),
                ]
            ).lower()
            if q_low not in haystack:
                continue
        filtered.append(row)

    return PeopleListResponse(
        profileConfirmed=confirmed,
        totalFounders=len(all_rows),
        sendableCount=sendable_total,
        filteredCount=len(filtered),
        filterOptions=options,
        items=filtered,
    )


@router.get("/{person_id}", response_model=PersonDetailResponse)
async def get_person_detail(person_id: str) -> PersonDetailResponse:
    """Return complete founder & startup drawer details, notes, and draft history."""
    oid = _parse_object_id(person_id, "personId")
    person = await PersonDocument.get(oid)
    if person is None:
        raise HTTPException(status_code=404, detail="Founder not found.")
    startup = await StartupDocument.get(person.startupId)
    if startup is None:
        raise HTTPException(status_code=404, detail="Startup not found.")

    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    confirmed = bool(profile and profile.confirmed)

    all_rows, _ = await _build_ranked_rows(profile if confirmed else None)
    matching_row = next((r for r in all_rows if r.personId == str(person.id)), None)
    if matching_row is None:
        raise HTTPException(status_code=404, detail="Founder row unavailable.")

    cands = await EmailCandidateDocument.find(
        EmailCandidateDocument.personId == person.id
    ).to_list()
    cand_summaries = [
        EmailBadgeSummary(
            address=c.address,
            status=c.status,
            method=c.method,
            emailType=c.emailType,
            usable=c.status in USABLE_EMAIL_STATUSES,
        )
        for c in cands
    ]

    notes = (
        await NoteDocument.find(NoteDocument.personId == person.id)
        .sort("-at")
        .to_list()
    )
    drafts = (
        await DraftDocument.find(
            DraftDocument.userId == user.id,
            DraftDocument.personId == person.id,
        )
        .sort("-updatedAt")
        .to_list()
    )

    return PersonDetailResponse(
        row=matching_row,
        startupDescription=startup.description,
        whyIWouldJoin=startup.whyIWouldJoin,
        founderEducation=person.background.education,
        founderPastCompanies=person.background.pastCompanies,
        startupSourceUrl=startup.sourceUrl,
        startupSourceName=startup.sourceName,
        founderSourceUrl=person.sourceUrl,
        collectedAt=startup.collectedAt,
        emailCandidates=cand_summaries,
        notes=[
            NoteItemResponse(
                id=str(n.id),
                personId=str(n.personId),
                text=n.text,
                at=n.at,
                reminderAt=n.reminderAt,
            )
            for n in notes
            if n.id is not None
        ],
        drafts=[
            DraftBriefItem(
                id=str(d.id),
                subject=d.subject,
                status=d.status,
                template=d.template,
                tone=d.tone,
                regenCount=d.regenCount,
                updatedAt=d.updatedAt,
            )
            for d in drafts
            if d.id is not None
        ],
    )


@router.post("/{person_id}/do-not-contact", response_model=RankedPersonRow)
async def set_do_not_contact(
    person_id: str,
    payload: DoNotContactRequest,
) -> RankedPersonRow:
    """Toggle `doNotContact` on a founder (immediately removes from `sendable`) and audit."""
    oid = _parse_object_id(person_id, "personId")
    person = await PersonDocument.get(oid)
    if person is None:
        raise HTTPException(status_code=404, detail="Founder not found.")

    person.doNotContact = payload.doNotContact
    await person.save()

    await EventDocument(
        personId=person.id,
        type="do_not_contact_changed",
        detail={"doNotContact": payload.doNotContact},
    ).insert()

    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    confirmed = bool(profile and profile.confirmed)
    all_rows, _ = await _build_ranked_rows(profile if confirmed else None)
    row = next((r for r in all_rows if r.personId == str(person.id)), None)
    if row is None:
        raise HTTPException(status_code=404, detail="Founder row unavailable.")
    return row


@router.post("/{person_id}/tracker", response_model=RankedPersonRow)
async def add_person_to_tracker(
    person_id: str,
    payload: TrackerQuickAddRequest,
) -> RankedPersonRow:
    """Add a founder into the outreach tracker (`new` stage by default) and log event."""
    oid = _parse_object_id(person_id, "personId")
    person = await PersonDocument.get(oid)
    if person is None:
        raise HTTPException(status_code=404, detail="Founder not found.")

    person.trackerStage = payload.stage.strip().lower() or "new"
    await person.save()

    await EventDocument(
        personId=person.id,
        type="tracker_stage_set",
        detail={"stage": person.trackerStage},
    ).insert()

    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    confirmed = bool(profile and profile.confirmed)
    all_rows, _ = await _build_ranked_rows(profile if confirmed else None)
    row = next((r for r in all_rows if r.personId == str(person.id)), None)
    if row is None:
        raise HTTPException(status_code=404, detail="Founder row unavailable.")
    return row


@router.post("/{person_id}/notes", response_model=NoteItemResponse)
async def create_person_note(
    person_id: str,
    payload: CreateNoteRequest,
) -> NoteItemResponse:
    """Attach a note (and optional reminder date) to a founder."""
    oid = _parse_object_id(person_id, "personId")
    person = await PersonDocument.get(oid)
    if person is None:
        raise HTTPException(status_code=404, detail="Founder not found.")

    clean_text = payload.text.strip()
    if not clean_text:
        raise HTTPException(status_code=400, detail="Note text cannot be empty.")

    note = NoteDocument(
        personId=person.id,
        text=clean_text,
        at=_utc_now(),
        reminderAt=payload.reminderAt,
    )
    await note.insert()

    await EventDocument(
        personId=person.id,
        type="note_added",
        detail={"noteId": str(note.id), "hasReminder": payload.reminderAt is not None},
    ).insert()

    return NoteItemResponse(
        id=str(note.id),
        personId=str(note.personId),
        text=note.text,
        at=note.at,
        reminderAt=note.reminderAt,
    )


@router.delete("/notes/{note_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_person_note(note_id: str) -> None:
    """Delete a founder note by ID."""
    oid = _parse_object_id(note_id, "noteId")
    note = await NoteDocument.get(oid)
    if note is None:
        raise HTTPException(status_code=404, detail="Note not found.")
    await note.delete()
