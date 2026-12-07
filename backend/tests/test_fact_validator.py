# Plain-English purpose:
# Unit tests for Phase 5 `fact_validator.py` and deterministic draft fallback:
# verifies rejection of unknown fact IDs, hallucinated numbers/colleges, >120-word
# bodies, flattery/AI clichés, and missing 15-20 minute chat asks.

from __future__ import annotations

import pytest

from app.schemas.drafts import AllowedFact, DraftLLMOutput
from app.services.draft_generator import (
    build_deterministic_template_draft,
    ensure_cta_in_body,
    format_startup_topic,
)
from app.services.fact_validator import validate_draft_output


def _sample_allowed_facts() -> list[AllowedFact]:
    return [
        AllowedFact(
            id="res_edu_1",
            owner="student",
            category="education",
            text="B.Tech CSE, IIT Delhi",
            source="resume",
        ),
        AllowedFact(
            id="res_proj_1",
            owner="student",
            category="projects",
            text="Built an async FastAPI and React developer workflow tool",
            source="resume",
        ),
        AllowedFact(
            id="fnd_name",
            owner="founder",
            category="founder_identity",
            text="Vansh Ramani (Founder/CTO)",
            source="https://www.ycombinator.com/companies/ramain",
        ),
        AllowedFact(
            id="fnd_edu_1",
            owner="founder",
            category="founder_education",
            text="IIT Delhi",
            source="https://www.ycombinator.com/companies/ramain",
        ),
        AllowedFact(
            id="stp_name",
            owner="startup",
            category="startup_name",
            text="RamAIn (Bengaluru, Pre-Seed)",
            source="https://www.ycombinator.com/companies/ramain",
        ),
        AllowedFact(
            id="stp_desc",
            owner="startup",
            category="startup_description",
            text="AI agents with a computer to automate enterprise business tasks",
            source="https://www.ycombinator.com/companies/ramain",
        ),
    ]


@pytest.mark.parametrize(
    "template",
    [
        "initial_outreach",
        "follow_up",
        "thank_you_after_call",
        "meeting_request",
        "referral_request",
    ],
)
def test_deterministic_templates_pass_all_validator_rules(template: str) -> None:
    facts = _sample_allowed_facts()
    draft = build_deterministic_template_draft(
        template=template,  # type: ignore[arg-type]
        tone="warm",
        allowed_facts=facts,
        founder_name="Vansh Ramani",
        startup_name="RamAIn",
        shared_connection_label="Shared alma mater · IIT Delhi",
        shared_connection_fact_id="res_edu_1",
    )
    res = validate_draft_output(draft, facts, "Vansh Ramani", "RamAIn")
    assert res.passed is True, res.issues
    assert res.word_count <= 120


def test_rejects_unknown_fact_id_and_hallucinated_college_or_number() -> None:
    facts = _sample_allowed_facts()
    bad_draft = DraftLLMOutput(
        subject="Quick note on RamAIn",
        body=(
            "Hi Vansh, I loved seeing RamAIn scale to 50000 users! As a fellow IIT Bombay "
            "student building FastAPI enterprise agents, would you have a 15-minute chat?"
        ),
        usedFactIds=["res_edu_1", "invented_id_99", "stp_desc"],
        sharedConnectionFactId="res_edu_1",
        cta="Would you have a 15-minute chat?",
    )
    res = validate_draft_output(bad_draft, facts, "Vansh Ramani", "RamAIn")
    assert res.passed is False
    joined = " | ".join(res.issues)
    assert "invented_id_99" in joined
    assert "IIT Bombay" in joined
    assert "50000" in joined


def test_rejects_over_120_words_and_flattery_or_ai_slop() -> None:
    facts = _sample_allowed_facts()
    filler = " ".join(["engineering"] * 110)
    slop_draft = DraftLLMOutput(
        subject="Your visionary work at RamAIn",
        body=(
            f"Hi Vansh, hope this email finds you well. Your game-changing enterprise agents "
            f"at RamAIn are awe-inspiring. {filler} Would you have a 15-minute chat?"
        ),
        usedFactIds=["res_proj_1", "stp_desc"],
        sharedConnectionFactId="res_proj_1",
        cta="Would you have a 15-minute chat?",
    )
    res = validate_draft_output(slop_draft, facts, "Vansh Ramani", "RamAIn")
    assert res.passed is False
    joined = " | ".join(res.issues)
    assert "120-word cap" in joined
    assert "flattery" in joined
    assert "false familiarity" in joined


def test_accepts_short_year_range_and_auto_appends_cta_to_body() -> None:
    facts = _sample_allowed_facts() + [
        AllowedFact(
            id="res_edu_yr",
            owner="student",
            category="education",
            text="AISSMS IOIT, Pune 2023 – 2027",
            source="resume",
        )
    ]
    llm_out = DraftLLMOutput(
        subject="Engineering chat — RamAIn",
        body=(
            "Hi Vansh,\n\nI'm a Computer Engineering student (2023‑27) who built an async "
            "FastAPI and React developer workflow tool. I've been reading about how RamAIn "
            "automates enterprise business tasks with AI agents.\n\nThanks,"
        ),
        usedFactIds=["res_edu_yr", "res_proj_1", "stp_name", "stp_desc"],
        sharedConnectionFactId="res_proj_1",
        cta="Would you be open to a quick 15-20 minute chat next week?",
    )
    merged = ensure_cta_in_body(llm_out)
    assert "15-20 minute chat" in merged.body
    assert merged.body.endswith("Thanks,")

    res = validate_draft_output(merged, facts, "Vansh Ramani", "RamAIn")
    assert res.passed is True, res.issues


def test_template_formatting_cleans_title_case_and_avoids_stiff_focus_phrase() -> None:
    assert (
        format_startup_topic("Battery Observability Platform for Electric Vehicles")
        == "battery observability platform for electric vehicles"
    )
    assert (
        format_startup_topic("AI Operating System for Debt Settlement")
        == "AI operating system for debt settlement"
    )
    facts = _sample_allowed_facts() + [
        AllowedFact(id="ans_sec_1", owner="student", category="sector_interest", text="AI", source="answers")
    ]
    draft = build_deterministic_template_draft(
        template="initial_outreach",
        tone="warm",
        allowed_facts=facts,
        founder_name="Vansh Ramani",
        startup_name="RamAIn",
        shared_connection_label="Sector · AI",
        shared_connection_fact_id="ans_sec_1",
    )
    assert "I focus on AI" not in draft.body

