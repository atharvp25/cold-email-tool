# Plain-English purpose:
# Thin FastAPI router for Phase 2 user onboarding: CV upload (PDF/DOCX or `/samples/`),
# background questionnaire, separated fact editing/removal/addition, confirmation gate,
# and full profile deletion.

from __future__ import annotations

import secrets
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status

from app.core.config import REPO_ROOT
from app.core.security import verify_access_token
from app.db.mongo import ensure_demo_user
from app.models.profile import AnswerFacts, FactItem, ProfileDocument, ResumeFacts
from app.schemas.profile import (
    AddFactRequest,
    ProfileResponse,
    QuestionnaireInput,
    UpdateFactRequest,
    count_active_facts,
)
from app.services.resume_parser import ResumeParseError, parse_resume_document

router = APIRouter(
    prefix="/api/profile",
    tags=["profile"],
    dependencies=[Depends(verify_access_token)],
)

SAMPLES_DIR = REPO_ROOT / "samples"


def _utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _list_sample_files() -> list[str]:
    if not SAMPLES_DIR.exists():
        return []
    return sorted(
        p.name
        for p in SAMPLES_DIR.iterdir()
        if p.is_file() and p.suffix.lower() in {".pdf", ".docx"}
    )


def _to_response(profile: ProfileDocument | None) -> ProfileResponse:
    samples = _list_sample_files()
    if profile is None:
        return ProfileResponse(exists=False, availableSamples=samples)
    return ProfileResponse(
        exists=True,
        resumeFilename=profile.resumeFilename,
        hasResumeText=bool(profile.rawResumeText),
        extractionMethod=profile.extractionMethod,
        extractionWarning=profile.extractionWarning,
        confirmed=profile.confirmed,
        confirmedAt=profile.confirmedAt,
        fromResume=profile.fromResume,
        fromAnswers=profile.fromAnswers,
        availableSamples=samples,
        activeFactCount=count_active_facts(profile.fromResume, profile.fromAnswers),
    )


async def _get_or_create_profile() -> ProfileDocument:
    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    if profile is None:
        profile = ProfileDocument(userId=user.id)
        await profile.insert()
    return profile


@router.get("", response_model=ProfileResponse)
async def get_profile() -> ProfileResponse:
    """Return separated `fromResume` and `fromAnswers` facts plus confirmation status."""
    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    return _to_response(profile)


@router.post("/resume", response_model=ProfileResponse)
async def upload_resume(file: UploadFile = File(...)) -> ProfileResponse:
    """Parse an uploaded PDF/DOCX CV and populate `fromResume` (unconfirmed until reviewed)."""
    content = await file.read()
    filename = file.filename or "resume.pdf"
    try:
        parsed = await parse_resume_document(filename=filename, content=content)
    except ResumeParseError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    profile = await _get_or_create_profile()
    profile.resumeFilename = filename
    profile.rawResumeText = parsed.raw_text
    profile.fromResume = parsed.resume_facts
    profile.extractionMethod = parsed.method
    profile.extractionWarning = parsed.warning
    profile.confirmed = False
    profile.confirmedAt = None
    profile.updatedAt = _utc_now()
    await profile.save()
    return _to_response(profile)


@router.post("/samples/{sample_name}", response_model=ProfileResponse)
async def load_sample_resume(sample_name: str) -> ProfileResponse:
    """Convenience loader for a gitignored CV dropped into `/samples/`."""
    safe_name = Path(sample_name).name
    target = SAMPLES_DIR / safe_name
    if not target.is_file() or target.suffix.lower() not in {".pdf", ".docx"}:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Sample file {safe_name!r} not found in /samples/.",
        )
    try:
        parsed = await parse_resume_document(
            filename=safe_name,
            content=target.read_bytes(),
        )
    except ResumeParseError as exc:
        raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail=str(exc)) from exc

    profile = await _get_or_create_profile()
    profile.resumeFilename = safe_name
    profile.rawResumeText = parsed.raw_text
    profile.fromResume = parsed.resume_facts
    profile.extractionMethod = parsed.method
    profile.extractionWarning = parsed.warning
    profile.confirmed = False
    profile.confirmedAt = None
    profile.updatedAt = _utc_now()
    await profile.save()
    return _to_response(profile)


def _make_answer_list(items: list[str], prefix: str) -> list[FactItem]:
    out: list[FactItem] = []
    seen: set[str] = set()
    for raw in items:
        clean = raw.strip()
        if not clean or clean.lower() in seen:
            continue
        seen.add(clean.lower())
        out.append(
            FactItem(
                id=f"{prefix}_{len(out) + 1}",
                text=clean,
                source="answers",
                removed=False,
            )
        )
    return out


@router.post("/answers", response_model=ProfileResponse)
async def save_questionnaire_answers(payload: QuestionnaireInput) -> ProfileResponse:
    """Store student questionnaire answers in `fromAnswers` (resets confirmation until reviewed)."""
    profile = await _get_or_create_profile()
    stage_clean = (payload.stagePref or "").strip()
    hometown_clean = (payload.hometown or "").strip()

    profile.fromAnswers = AnswerFacts(
        targetRoles=_make_answer_list(payload.targetRoles, "ans_role"),
        sectors=_make_answer_list(payload.sectors, "ans_sec"),
        cities=_make_answer_list(payload.cities, "ans_city"),
        stagePref=(
            FactItem(id="ans_stage_1", text=stage_clean, source="answers", removed=False)
            if stage_clean
            else None
        ),
        hobbies=_make_answer_list(payload.hobbies, "ans_hob"),
        hometown=(
            FactItem(id="ans_home_1", text=hometown_clean, source="answers", removed=False)
            if hometown_clean
            else None
        ),
        outsideCollege=_make_answer_list(payload.outsideCollege, "ans_out"),
    )
    if profile.extractionMethod is None:
        profile.extractionMethod = "manual"
    profile.confirmed = False
    profile.confirmedAt = None
    profile.updatedAt = _utc_now()
    await profile.save()
    return _to_response(profile)


@router.post("/facts", response_model=ProfileResponse)
async def add_custom_fact(payload: AddFactRequest) -> ProfileResponse:
    """Append a user-authored fact (`source='user_added'`) to a chosen category."""
    clean_text = payload.text.strip()
    if not clean_text:
        raise HTTPException(status_code=400, detail="Fact text cannot be empty.")

    profile = await _get_or_create_profile()
    new_fact = FactItem(
        id=f"usr_{secrets.token_hex(4)}",
        text=clean_text,
        source="user_added",
        removed=False,
    )

    if payload.section == "fromResume":
        if not hasattr(profile.fromResume, payload.category):
            raise HTTPException(status_code=400, detail=f"Invalid resume category: {payload.category}")
        getattr(profile.fromResume, payload.category).append(new_fact)
    else:
        if payload.category in ("stagePref", "hometown"):
            setattr(profile.fromAnswers, payload.category, new_fact)
        elif hasattr(profile.fromAnswers, payload.category):
            getattr(profile.fromAnswers, payload.category).append(new_fact)
        else:
            raise HTTPException(status_code=400, detail=f"Invalid answer category: {payload.category}")

    profile.confirmed = False
    profile.confirmedAt = None
    profile.updatedAt = _utc_now()
    await profile.save()
    return _to_response(profile)


def _find_fact_by_id(
    from_resume: ResumeFacts,
    from_answers: AnswerFacts,
    fact_id: str,
) -> FactItem | None:
    for group in (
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
        for item in group:
            if item.id == fact_id:
                return item
    if from_answers.stagePref and from_answers.stagePref.id == fact_id:
        return from_answers.stagePref
    if from_answers.hometown and from_answers.hometown.id == fact_id:
        return from_answers.hometown
    return None


@router.patch("/facts/{fact_id}", response_model=ProfileResponse)
async def update_fact(fact_id: str, payload: UpdateFactRequest) -> ProfileResponse:
    """Edit text or toggle `removed` on an individual fact."""
    profile = await _get_or_create_profile()
    target = _find_fact_by_id(profile.fromResume, profile.fromAnswers, fact_id)
    if target is None:
        raise HTTPException(status_code=404, detail=f"Fact {fact_id!r} not found.")

    if payload.text is not None:
        clean = payload.text.strip()
        if not clean:
            raise HTTPException(status_code=400, detail="Fact text cannot be empty.")
        target.text = clean
    if payload.removed is not None:
        target.removed = payload.removed

    profile.confirmed = False
    profile.confirmedAt = None
    profile.updatedAt = _utc_now()
    await profile.save()
    return _to_response(profile)


@router.post("/confirm", response_model=ProfileResponse)
async def confirm_profile() -> ProfileResponse:
    """Explicit human confirmation gate required before deterministic founder matching runs."""
    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    if profile is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Upload a CV or fill out your background answers before confirming.",
        )
    active = count_active_facts(profile.fromResume, profile.fromAnswers)
    if active == 0:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="At least one active (non-removed) fact is required to confirm your profile.",
        )

    profile.confirmed = True
    profile.confirmedAt = _utc_now()
    profile.updatedAt = _utc_now()
    await profile.save()
    return _to_response(profile)


@router.delete("", response_model=ProfileResponse)
async def delete_profile() -> ProfileResponse:
    """Permanently delete stored CV text, filename, and all profile facts."""
    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    if profile is not None:
        await profile.delete()
    return _to_response(None)
