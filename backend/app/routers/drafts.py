# Plain-English purpose:
# Thin FastAPI router for Phase 5 outreach drafts: single/bulk generation, editing,
# regeneration (with counter + revision history), explicit human approval gate,
# demo-redirected SMTP sending, and manual "Mark as sent" fallback.

from __future__ import annotations

from datetime import datetime, timezone

from beanie import PydanticObjectId
from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import Settings, get_settings
from app.core.demo_mode import (
    DemoModeSafetyError,
    build_safe_compose_links,
    enforce_demo_recipient,
)
from app.core.security import verify_access_token
from app.db.mongo import ensure_demo_user
from app.models import (
    DraftDocument,
    DraftRevision,
    EmailCandidateDocument,
    EventDocument,
    PersonDocument,
    ProfileDocument,
    StartupDocument,
)
from app.schemas.drafts import (
    BulkGenerateResponse,
    DraftDetailResponse,
    DraftLLMOutput,
    DraftsListResponse,
    GenerateDraftsRequest,
    RegenerateDraftRequest,
    SendDraftResponse,
    UpdateDraftRequest,
)
from app.services.draft_generator import (
    build_allowed_facts,
    generate_validated_draft,
)
from app.services.fact_validator import count_words, validate_draft_output
from app.services.mailer import (
    SendGuardError,
    count_sends_today,
    send_approved_draft,
)
from app.services.matching import USABLE_EMAIL_STATUSES, select_best_email

router = APIRouter(
    prefix="/api/drafts",
    tags=["drafts"],
    dependencies=[Depends(verify_access_token)],
)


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


async def _hydrate_draft_detail(
    draft: DraftDocument,
    profile: ProfileDocument | None,
    settings: Settings,
) -> DraftDetailResponse:
    person = await PersonDocument.get(draft.personId)
    if person is None:
        raise HTTPException(status_code=404, detail="Founder for draft not found.")
    startup = await StartupDocument.get(person.startupId)
    if startup is None:
        raise HTTPException(status_code=404, detail="Startup for draft not found.")

    cands = await EmailCandidateDocument.find(
        EmailCandidateDocument.personId == person.id
    ).to_list()
    best_email = select_best_email(cands)
    intended = best_email.address or f"founder@{startup.domain}"

    allowed = (
        build_allowed_facts(profile, startup, person)
        if profile is not None
        else []
    )
    allowed_map = {f.id: f for f in allowed}
    used_facts = [allowed_map[fid] for fid in draft.usedFactIds if fid in allowed_map]

    val_passed = True
    val_issues: list[str] = []
    if allowed:
        val = validate_draft_output(
            DraftLLMOutput(
                subject=draft.subject,
                body=draft.body,
                usedFactIds=draft.usedFactIds,
                sharedConnectionFactId=draft.sharedConnectionFactId or (draft.usedFactIds[0] if draft.usedFactIds else ""),
                cta=draft.cta,
            ),
            allowed,
            person.name,
            startup.name,
        )
        val_passed = val.passed
        val_issues = val.issues

    compose = build_safe_compose_links(
        intended_email=intended,
        subject=draft.subject,
        body=draft.body,
        founder_name=person.name,
        startup_name=startup.name,
        settings=settings,
    )

    return DraftDetailResponse(
        id=str(draft.id),
        personId=str(person.id),
        founderName=person.name,
        founderRole=person.role,
        startupName=startup.name,
        startupDomain=startup.domain,
        startupCity=startup.city,
        intendedEmail=best_email.address,
        emailStatus=best_email.status,
        subject=draft.subject,
        body=draft.body,
        cta=draft.cta,
        wordCount=count_words(draft.body),
        usedFactIds=draft.usedFactIds,
        usedFacts=used_facts,
        allowedFacts=allowed,
        sharedConnection=draft.sharedConnection,
        sharedConnectionFactId=draft.sharedConnectionFactId,
        generationMethod=draft.generationMethod,
        tone=draft.tone,
        template=draft.template,
        status=draft.status,
        regenCount=draft.regenCount,
        resumeAttached=draft.resumeAttached,
        resumeFilename=profile.resumeFilename if profile else None,
        validationPassed=val_passed,
        validationIssues=val_issues,
        gmailComposeUrl=compose["gmailUrl"],
        mailtoUrl=compose["mailtoUrl"],
        demoRecipient=compose["actualTo"],
        demoMode=settings.demo_mode,
        sentAt=draft.sentAt,
        deliveredTo=draft.deliveredTo,
        updatedAt=draft.updatedAt,
        history=draft.history,
    )


@router.get("", response_model=DraftsListResponse)
async def list_drafts(
    settings: Settings = Depends(get_settings),
) -> DraftsListResponse:
    """List all outreach drafts for the demo user along with daily send usage."""
    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    drafts = (
        await DraftDocument.find(DraftDocument.userId == user.id)
        .sort("-updatedAt")
        .to_list()
    )
    sent_today = await count_sends_today(user.id, settings)
    items = [await _hydrate_draft_detail(d, profile, settings) for d in drafts]
    return DraftsListResponse(
        demoMode=settings.demo_mode,
        testEmail=settings.test_email,
        dailySendCap=settings.daily_send_cap,
        sentToday=sent_today,
        items=items,
    )


@router.get("/{draft_id}", response_model=DraftDetailResponse)
async def get_draft(
    draft_id: str,
    settings: Settings = Depends(get_settings),
) -> DraftDetailResponse:
    """Fetch a single draft with resolved facts and live validation state."""
    oid = _parse_oid(draft_id, "draftId")
    draft = await DraftDocument.get(oid)
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found.")
    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    return await _hydrate_draft_detail(draft, profile, settings)


@router.post("/generate", response_model=BulkGenerateResponse)
async def generate_drafts(
    payload: GenerateDraftsRequest,
    settings: Settings = Depends(get_settings),
) -> BulkGenerateResponse:
    """Generate fact-validated outreach drafts for one or more sendable founders."""
    if not payload.personIds:
        raise HTTPException(status_code=400, detail="Select at least one founder.")

    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    if profile is None or not profile.confirmed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Confirm your CV & background facts in Profile before generating drafts.",
        )

    created_details: list[DraftDetailResponse] = []
    skipped_reasons: list[str] = []

    for raw_pid in payload.personIds:
        try:
            pid = _parse_oid(raw_pid, "personId")
        except HTTPException:
            skipped_reasons.append(f"{raw_pid}: invalid ID")
            continue

        person = await PersonDocument.get(pid)
        if person is None:
            skipped_reasons.append(f"{raw_pid}: founder not found")
            continue
        if person.doNotContact:
            skipped_reasons.append(f"{person.name}: marked Do-Not-Contact")
            continue

        startup = await StartupDocument.get(person.startupId)
        if startup is None:
            skipped_reasons.append(f"{person.name}: startup missing")
            continue

        cands = await EmailCandidateDocument.find(
            EmailCandidateDocument.personId == person.id
        ).to_list()
        best_email = select_best_email(cands)
        if best_email.status not in USABLE_EMAIL_STATUSES:
            skipped_reasons.append(f"{person.name}: no usable email candidate")
            continue

        bundle = await generate_validated_draft(
            profile=profile,
            startup=startup,
            person=person,
            template=payload.template,
            tone=payload.tone,
        )

        existing = await DraftDocument.find_one(
            DraftDocument.userId == user.id,
            DraftDocument.personId == person.id,
        )
        now = _utc_now()
        revision = DraftRevision(
            at=now,
            reason=f"generated ({bundle.method})",
            subject=bundle.output.subject,
            body=bundle.output.body,
            usedFactIds=bundle.output.usedFactIds,
        )

        if existing is None:
            draft_doc = DraftDocument(
                userId=user.id,
                personId=person.id,
                subject=bundle.output.subject,
                body=bundle.output.body,
                cta=bundle.output.cta,
                usedFactIds=bundle.output.usedFactIds,
                sharedConnection=bundle.shared_connection_label,
                sharedConnectionFactId=bundle.output.sharedConnectionFactId,
                generationMethod=bundle.method,
                tone=payload.tone,
                template=payload.template,
                status="draft",
                regenCount=0,
                resumeAttached=payload.resumeAttached,
                history=[revision],
                createdAt=now,
                updatedAt=now,
            )
            await draft_doc.insert()
        else:
            existing.subject = bundle.output.subject
            existing.body = bundle.output.body
            existing.cta = bundle.output.cta
            existing.usedFactIds = bundle.output.usedFactIds
            existing.sharedConnection = bundle.shared_connection_label
            existing.sharedConnectionFactId = bundle.output.sharedConnectionFactId
            existing.generationMethod = bundle.method
            existing.tone = payload.tone
            existing.template = payload.template
            existing.status = "draft"
            existing.regenCount += 1
            existing.resumeAttached = payload.resumeAttached
            existing.history.append(revision)
            existing.updatedAt = now
            await existing.save()
            draft_doc = existing

        person.trackerStage = "drafted"
        await person.save()

        await EventDocument(
            draftId=draft_doc.id,
            personId=person.id,
            type="draft_generated",
            detail={
                "method": bundle.method,
                "template": payload.template,
                "tone": payload.tone,
                "usedFactCount": len(bundle.output.usedFactIds),
            },
        ).insert()

        created_details.append(await _hydrate_draft_detail(draft_doc, profile, settings))

    return BulkGenerateResponse(
        generatedCount=len(created_details),
        skippedCount=len(skipped_reasons),
        skippedReasons=skipped_reasons,
        drafts=created_details,
    )


@router.patch("/{draft_id}", response_model=DraftDetailResponse)
async def edit_draft(
    draft_id: str,
    payload: UpdateDraftRequest,
    settings: Settings = Depends(get_settings),
) -> DraftDetailResponse:
    """Save manual subject/body edits, reset approval so human re-approves, and audit."""
    oid = _parse_oid(draft_id, "draftId")
    draft = await DraftDocument.get(oid)
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found.")

    changed_text = False
    if payload.subject is not None:
        clean_sub = payload.subject.strip()
        if not clean_sub:
            raise HTTPException(status_code=400, detail="Subject cannot be empty.")
        if clean_sub != draft.subject:
            draft.subject = clean_sub
            changed_text = True

    if payload.body is not None:
        clean_body = payload.body.strip()
        if not clean_body:
            raise HTTPException(status_code=400, detail="Body cannot be empty.")
        if count_words(clean_body) > 120:
            raise HTTPException(
                status_code=400,
                detail=f"Draft body exceeds the 120-word cap ({count_words(clean_body)} words).",
            )
        if clean_body != draft.body:
            draft.body = clean_body
            changed_text = True

    if payload.resumeAttached is not None:
        draft.resumeAttached = payload.resumeAttached

    now = _utc_now()
    if changed_text:
        if draft.status == "approved":
            draft.status = "draft"
        draft.history.append(
            DraftRevision(
                at=now,
                reason="manual_edit",
                subject=draft.subject,
                body=draft.body,
                usedFactIds=draft.usedFactIds,
            )
        )
    draft.updatedAt = now
    await draft.save()

    await EventDocument(
        draftId=draft.id,
        personId=draft.personId,
        type="draft_edited",
        detail={"wordCount": count_words(draft.body), "resumeAttached": draft.resumeAttached},
    ).insert()

    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    return await _hydrate_draft_detail(draft, profile, settings)


@router.post("/{draft_id}/regenerate", response_model=DraftDetailResponse)
async def regenerate_draft(
    draft_id: str,
    payload: RegenerateDraftRequest,
    settings: Settings = Depends(get_settings),
) -> DraftDetailResponse:
    """Regenerate draft with updated tone/template, increment `regenCount`, and audit."""
    oid = _parse_oid(draft_id, "draftId")
    draft = await DraftDocument.get(oid)
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found.")

    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    if profile is None or not profile.confirmed:
        raise HTTPException(status_code=400, detail="Confirm your profile before regenerating.")

    person = await PersonDocument.get(draft.personId)
    startup = await StartupDocument.get(person.startupId) if person else None
    if person is None or startup is None:
        raise HTTPException(status_code=404, detail="Founder or startup not found.")

    next_template = payload.template or draft.template
    next_tone = payload.tone or draft.tone

    bundle = await generate_validated_draft(
        profile=profile,
        startup=startup,
        person=person,
        template=next_template,
        tone=next_tone,
    )

    now = _utc_now()
    draft.subject = bundle.output.subject
    draft.body = bundle.output.body
    draft.cta = bundle.output.cta
    draft.usedFactIds = bundle.output.usedFactIds
    draft.sharedConnection = bundle.shared_connection_label
    draft.sharedConnectionFactId = bundle.output.sharedConnectionFactId
    draft.generationMethod = bundle.method
    draft.template = next_template
    draft.tone = next_tone
    draft.status = "draft"
    draft.regenCount += 1
    draft.history.append(
        DraftRevision(
            at=now,
            reason=f"regenerated #{draft.regenCount} ({bundle.method})",
            subject=draft.subject,
            body=draft.body,
            usedFactIds=draft.usedFactIds,
        )
    )
    draft.updatedAt = now
    await draft.save()

    await EventDocument(
        draftId=draft.id,
        personId=person.id,
        type="draft_regenerated",
        detail={
            "regenCount": draft.regenCount,
            "method": bundle.method,
            "template": next_template,
            "tone": next_tone,
        },
    ).insert()

    return await _hydrate_draft_detail(draft, profile, settings)


@router.post("/{draft_id}/approve", response_model=DraftDetailResponse)
async def approve_draft(
    draft_id: str,
    settings: Settings = Depends(get_settings),
) -> DraftDetailResponse:
    """Explicit human approval gate required before any draft can be sent."""
    oid = _parse_oid(draft_id, "draftId")
    draft = await DraftDocument.get(oid)
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found.")

    if count_words(draft.body) > 120:
        raise HTTPException(
            status_code=400,
            detail="Cannot approve a draft over 120 words.",
        )

    draft.status = "approved"
    draft.updatedAt = _utc_now()
    await draft.save()

    person = await PersonDocument.get(draft.personId)
    if person is not None:
        person.trackerStage = "approved"
        await person.save()

    await EventDocument(
        draftId=draft.id,
        personId=draft.personId,
        type="draft_approved",
        detail={"subject": draft.subject},
    ).insert()

    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    return await _hydrate_draft_detail(draft, profile, settings)


@router.post("/{draft_id}/send", response_model=SendDraftResponse)
async def send_draft_endpoint(
    draft_id: str,
    settings: Settings = Depends(get_settings),
) -> SendDraftResponse:
    """Send an approved draft via SMTP (always redirected to TEST_EMAIL in DEMO_MODE)."""
    oid = _parse_oid(draft_id, "draftId")
    draft = await DraftDocument.get(oid)
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found.")

    person = await PersonDocument.get(draft.personId)
    if person is None:
        raise HTTPException(status_code=404, detail="Founder not found.")
    if person.doNotContact:
        raise HTTPException(status_code=400, detail="Founder is marked Do-Not-Contact.")
    startup = await StartupDocument.get(person.startupId)
    if startup is None:
        raise HTTPException(status_code=404, detail="Startup not found.")

    cands = await EmailCandidateDocument.find(
        EmailCandidateDocument.personId == person.id
    ).to_list()
    best_email = select_best_email(cands)
    if not best_email.address or not best_email.usable:
        raise HTTPException(status_code=400, detail="Founder has no usable email candidate.")

    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    sent_today = await count_sends_today(user.id, settings)

    try:
        delivery = await send_approved_draft(
            draft=draft,
            intended_email=best_email.address,
            founder_name=person.name,
            startup_name=startup.name,
            resume_filename=profile.resumeFilename if profile else None,
            sent_today=sent_today,
            settings=settings,
        )
    except (SendGuardError, DemoModeSafetyError) as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    now = _utc_now()
    if delivery.method == "smtp":
        draft.status = "sent"
        draft.sentAt = now
        draft.deliveredTo = delivery.target.actual_to
        draft.updatedAt = now
        await draft.save()

        person.trackerStage = "sent"
        await person.save()

        await EventDocument(
            draftId=draft.id,
            personId=person.id,
            type="draft_sent_smtp",
            detail={
                "actualTo": delivery.target.actual_to,
                "intendedTo": delivery.target.original_intended_to,
                "demoMode": delivery.target.demo_mode,
            },
        ).insert()
    else:
        await EventDocument(
            draftId=draft.id,
            personId=person.id,
            type="smtp_unavailable_compose_offered",
            detail={
                "actualTo": delivery.target.actual_to,
                "smtpError": delivery.smtp_error,
            },
        ).insert()

    updated_sent_today = await count_sends_today(user.id, settings)
    detail = await _hydrate_draft_detail(draft, profile, settings)
    return SendDraftResponse(
        draft=detail,
        deliveryMethod=delivery.method,
        actualRecipient=delivery.target.actual_to,
        intendedRecipient=delivery.target.original_intended_to,
        demoMode=delivery.target.demo_mode,
        bannerNote=delivery.target.banner_note,
        gmailComposeUrl=delivery.gmail_url,
        mailtoUrl=delivery.mailto_url,
        sentToday=updated_sent_today,
        dailySendCap=settings.daily_send_cap,
        smtpError=delivery.smtp_error,
    )


@router.post("/{draft_id}/mark-sent", response_model=DraftDetailResponse)
async def mark_draft_sent_manually(
    draft_id: str,
    settings: Settings = Depends(get_settings),
) -> DraftDetailResponse:
    """Manual 'Mark as sent' path after using the demo-safe Gmail/Mail compose link."""
    oid = _parse_oid(draft_id, "draftId")
    draft = await DraftDocument.get(oid)
    if draft is None:
        raise HTTPException(status_code=404, detail="Draft not found.")
    if draft.status not in {"approved", "sent"}:
        raise HTTPException(
            status_code=400,
            detail="Approve the draft first before marking it as sent.",
        )

    user = await ensure_demo_user()
    sent_today = await count_sends_today(user.id, settings)
    if draft.status != "sent" and sent_today >= settings.daily_send_cap:
        raise HTTPException(
            status_code=400,
            detail=f"Daily send cap reached ({sent_today}/{settings.daily_send_cap}).",
        )

    person = await PersonDocument.get(draft.personId)
    startup = await StartupDocument.get(person.startupId) if person else None
    cands = (
        await EmailCandidateDocument.find(
            EmailCandidateDocument.personId == draft.personId
        ).to_list()
        if person
        else []
    )
    best_email = select_best_email(cands)
    target = enforce_demo_recipient(
        intended_email=best_email.address or "founder@example.com",
        founder_name=person.name if person else "",
        startup_name=startup.name if startup else "",
        settings=settings,
    )

    now = _utc_now()
    draft.status = "sent"
    draft.sentAt = now
    draft.deliveredTo = target.actual_to
    draft.updatedAt = now
    await draft.save()

    if person is not None:
        person.trackerStage = "sent"
        await person.save()

    await EventDocument(
        draftId=draft.id,
        personId=draft.personId,
        type="draft_marked_sent",
        detail={
            "actualTo": target.actual_to,
            "demoMode": target.demo_mode,
        },
    ).insert()

    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    return await _hydrate_draft_detail(draft, profile, settings)

