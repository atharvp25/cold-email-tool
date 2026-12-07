# Plain-English purpose:
# Tests CSV startup import validation rules: domain deduplication, missing fields,
# LinkedIn source rejection, shared-platform domain rejection, and email syntax checks.

from __future__ import annotations

from scripts.import_startups import validate_csv_rows


def _valid_row(**overrides: str) -> dict[str, str]:
    base = {
        "name": "Clueso",
        "website": "https://clueso.io",
        "domain": "clueso.io",
        "sector": "AI;B2B SaaS",
        "city": "Bengaluru",
        "stage": "Seed",
        "team_size": "25",
        "description": "AI platform turning screen recordings into product videos and docs.",
        "why_i_would_join": "Applied LLM and TypeScript workflow engineering.",
        "hiring_signal": "Public careers/jobs link active on clueso.io",
        "founder_name": "Prajwal Prakash",
        "founder_role": "Co-Founder & CTO",
        "founder_education": "IIT Madras",
        "founder_past_companies": "Adobe",
        "source_url": "https://www.ycombinator.com/companies/clueso",
        "public_email": "",
        "email_type": "",
        "collected_at": "2026-12-06",
    }
    base.update(overrides)
    return base


def test_accepts_clean_sourced_row_with_empty_optional_fields() -> None:
    report = validate_csv_rows([_valid_row()])
    assert report.rows_read == 1
    assert report.rows_accepted == 1
    assert report.rows_rejected == 0
    item = report.accepted[0]
    assert item.domain == "clueso.io"
    assert item.public_email is None
    assert item.founder_education == ["IIT Madras"]


def test_deduplicates_duplicate_domains() -> None:
    rows = [
        _valid_row(name="Clueso", domain="clueso.io"),
        _valid_row(name="Clueso Duplicate", website="https://www.clueso.io/about", domain="www.clueso.io"),
    ]
    report = validate_csv_rows(rows)
    assert report.rows_accepted == 1
    assert report.rows_rejected == 1
    assert report.rejected[0].reason == "duplicate_domain"


def test_rejects_linkedin_source_and_shared_platform_domains() -> None:
    rows = [
        _valid_row(
            name="BadSource",
            website="https://badsource.in",
            domain="badsource.in",
            source_url="https://www.linkedin.com/company/badsource",
        ),
        _valid_row(
            name="AppOnly",
            website="https://play.google.com/store/apps/details?id=app",
            domain="play.google.com",
        ),
    ]
    report = validate_csv_rows(rows)
    assert report.rows_accepted == 0
    assert report.rows_rejected == 2
    assert "forbidden_source_domain" in report.rejected[0].reason
    assert "shared_platform_domain" in report.rejected[1].reason


def test_rejects_invalid_public_email_and_missing_required_fields() -> None:
    rows = [
        _valid_row(
            name="BadEmailCo",
            website="https://bademail.in",
            domain="bademail.in",
            public_email="not-an-email",
            email_type="generic_inbox",
        ),
        _valid_row(
            name="MissingEmailType",
            website="https://missingtype.in",
            domain="missingtype.in",
            public_email="hello@missingtype.in",
            email_type="",
        ),
        _valid_row(
            name="MissingFounder",
            website="https://nofounder.in",
            domain="nofounder.in",
            founder_name="",
        ),
    ]
    report = validate_csv_rows(rows)
    assert report.rows_accepted == 0
    assert report.rows_rejected == 3
    assert "invalid_public_email" in report.rejected[0].reason
    assert "invalid_email_type_for_public_email" in report.rejected[1].reason
    assert report.rejected[2].reason == "missing_required_field:founder_name"


def test_accepts_and_counts_team_personal_email_type() -> None:
    rows = [
        _valid_row(
            name="CARPL",
            website="https://carpl.ai",
            domain="carpl.ai",
            founder_name="Vidur Mahajan",
            public_email="dhruv.sahai@carpl.ai",
            email_type="team_personal",
        ),
        _valid_row(
            name="Retape",
            website="https://retape.ai",
            domain="retape.ai",
            founder_name="Sahil Singla",
            public_email="sahil@retape.ai",
            email_type="founder_personal",
        ),
    ]
    report = validate_csv_rows(rows)
    assert report.rows_accepted == 2
    assert report.email_type_counts["team_personal"] == 1
    assert report.email_type_counts["founder_personal"] == 1

