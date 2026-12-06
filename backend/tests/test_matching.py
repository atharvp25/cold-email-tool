# Plain-English purpose:
# Unit tests for Phase 3 deterministic 100-point founder matching:
# verifies confirmation gate, exact point breakdown, removed-fact exclusion,
# stale-data penalties, and `doNotContact` / missing-email removal from `sendable`.

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from beanie import PydanticObjectId

from app.models.email_candidate import EmailCandidateDocument, EmailChecks
from app.models.person import FounderBackground, PersonDocument
from app.models.profile import AnswerFacts, FactItem, ProfileDocument, ResumeFacts
from app.models.startup import StartupDocument
from app.services.matching import score_founder_match


def _make_profile(*, confirmed: bool = True) -> ProfileDocument:
    return ProfileDocument.model_construct(
        userId=PydanticObjectId(),
        confirmed=confirmed,
        fromResume=ResumeFacts(
            education=[
                FactItem(id="res_edu_1", text="B.Tech CS, IIT Delhi", source="resume"),
            ],
            experience=[
                FactItem(id="res_exp_1", text="Backend Intern at Meta", source="resume"),
            ],
            projects=[
                FactItem(
                    id="res_proj_1",
                    text="Built LLM agent workflow in Python, FastAPI, React, TypeScript, Docker, and MongoDB",
                    source="resume",
                ),
            ],
            skills=[
                FactItem(id="res_skl_1", text="Python, FastAPI, React, TypeScript, LLM, Open-Source APIs, MongoDB", source="resume"),
            ],
        ),
        fromAnswers=AnswerFacts(
            targetRoles=[FactItem(id="ans_role_1", text="Backend / AI Engineer Intern", source="answers")],
            sectors=[
                FactItem(id="ans_sec_1", text="AI", source="answers"),
                FactItem(id="ans_sec_2", text="B2B SaaS", source="answers"),
            ],
            cities=[FactItem(id="ans_city_1", text="Bengaluru", source="answers")],
            stagePref=FactItem(id="ans_stage_1", text="Pre-Seed", source="answers"),
        ),
    )


def _make_startup(*, days_old: int = 5) -> StartupDocument:
    sid = PydanticObjectId()
    return StartupDocument.model_construct(
        id=sid,
        name="RamAIn",
        website="https://ramain.ai",
        domain="ramain.ai",
        sector=["AI", "B2B SaaS"],
        city="Bengaluru",
        stage="Pre-Seed",
        teamSize=7,
        description="AI agents with a developer API platform to automate enterprise cloud workflows.",
        whyIWouldJoin="Applied LLM orchestration and full-stack TypeScript + FastAPI engineering.",
        hiringSignal="Public careers/jobs link active on ramain.ai",
        sourceUrl="https://www.ycombinator.com/companies/ramain",
        sourceName="Y Combinator Directory",
        collectedAt=datetime.now(timezone.utc) - timedelta(days=days_old),
    )


def _make_person(startup_id: PydanticObjectId, *, dnc: bool = False) -> PersonDocument:
    return PersonDocument.model_construct(
        id=PydanticObjectId(),
        startupId=startup_id,
        name="Vansh Ramani",
        role="Founder/CTO",
        background=FounderBackground(
            education=["IIT Delhi", "Carnegie Mellon University"],
            pastCompanies=["Meta"],
        ),
        sourceUrl="https://www.ycombinator.com/companies/ramain",
        doNotContact=dnc,
    )


def _make_public_email(person_id: PydanticObjectId) -> EmailCandidateDocument:
    return EmailCandidateDocument.model_construct(
        personId=person_id,
        address="founders@ramain.ai",
        emailType="generic_inbox",
        method="public_page",
        checks=EmailChecks(syntax=True),
        status="public",
    )


def test_unconfirmed_profile_scores_zero_and_blocks_personalization() -> None:
    profile = _make_profile(confirmed=False)
    startup = _make_startup()
    person = _make_person(startup.id)  # type: ignore[arg-type]
    email = _make_public_email(person.id)  # type: ignore[arg-type]

    res = score_founder_match(profile, startup, person, [email])
    assert res.score == 0
    assert res.breakdown == []
    assert res.sendable is True


def test_perfect_match_reaches_100_with_every_point_explained() -> None:
    profile = _make_profile(confirmed=True)
    startup = _make_startup(days_old=2)
    person = _make_person(startup.id)  # type: ignore[arg-type]
    email = _make_public_email(person.id)  # type: ignore[arg-type]

    res = score_founder_match(profile, startup, person, [email])
    assert res.score == 100
    assert sum(b.points for b in res.breakdown) == res.score
    assert all(b.reason for b in res.breakdown)
    assert any(c.kind == "shared_college" for c in res.connections)
    assert res.sendable is True


def test_removed_fact_is_excluded_and_stale_data_incurs_penalty() -> None:
    profile = _make_profile(confirmed=True)
    # Soft-remove both IIT Delhi and Meta facts
    profile.fromResume.education[0].removed = True
    profile.fromResume.experience[0].removed = True

    stale_startup = _make_startup(days_old=400)
    person = _make_person(stale_startup.id)  # type: ignore[arg-type]
    email = _make_public_email(person.id)  # type: ignore[arg-type]

    res = score_founder_match(profile, stale_startup, person, [email])
    by_key = {b.key: b for b in res.breakdown}
    assert by_key["shared_background"].points == 0
    assert by_key["data_quality"].points == 4  # 10 base - 6 stale penalty
    assert "-6 stale" in by_key["data_quality"].reason


def test_do_not_contact_or_missing_email_removes_from_sendable() -> None:
    profile = _make_profile(confirmed=True)
    startup = _make_startup()
    person_dnc = _make_person(startup.id, dnc=True)  # type: ignore[arg-type]
    email = _make_public_email(person_dnc.id)  # type: ignore[arg-type]

    res_dnc = score_founder_match(profile, startup, person_dnc, [email])
    assert res_dnc.sendable is False

    person_ok = _make_person(startup.id, dnc=False)  # type: ignore[arg-type]
    res_no_email = score_founder_match(profile, startup, person_ok, [])
    assert res_no_email.sendable is False
