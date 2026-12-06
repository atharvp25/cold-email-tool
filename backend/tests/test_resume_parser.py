# Plain-English purpose:
# Tests Phase 2 PDF and DOCX text extraction, deterministic heuristic fallback when
# zero LLM keys are configured, and rejection of unsupported/empty uploads.

from __future__ import annotations

import pytest

from app.core.config import Settings
from app.llm.base import UnifiedLLMClient
from app.services.resume_parser import (
    ResumeParseError,
    extract_resume_heuristic,
    extract_text_from_bytes,
    parse_resume_document,
)
from tests.fixtures.synthetic_student import (
    build_synthetic_docx_bytes,
    build_synthetic_pdf_bytes,
)


def test_extracts_text_from_synthetic_pdf_and_docx() -> None:
    pdf_text = extract_text_from_bytes("student_cv.pdf", build_synthetic_pdf_bytes())
    docx_text = extract_text_from_bytes("student_cv.docx", build_synthetic_docx_bytes())

    assert "IIT Delhi" in pdf_text
    assert "Swiggy" in pdf_text
    assert "IIT Delhi" in docx_text
    assert "FastAPI" in docx_text


@pytest.mark.asyncio
async def test_zero_key_resume_parser_uses_heuristic_fallback_transparently() -> None:
    zero_key_settings = Settings(
        LLM_PROVIDER="template",
        LLM_API_KEY="",
        MONGODB_URL="mongodb://localhost:27017/firstnote_test",
    )
    client = UnifiedLLMClient(settings=zero_key_settings)
    result = await parse_resume_document(
        filename="aarav_cv.pdf",
        content=build_synthetic_pdf_bytes(),
        llm_client=client,
    )

    assert result.method == "heuristic"
    assert result.warning is not None
    assert any("IIT Delhi" in f.text for f in result.resume_facts.education)
    assert any("Swiggy" in f.text for f in result.resume_facts.experience)
    assert any("FastAPI" in f.text for f in result.resume_facts.skills)
    assert all(f.source == "resume" for f in result.resume_facts.skills)


def test_heuristic_parser_never_invents_colleges_or_awards() -> None:
    minimal = "Rohan Verma\nPROJECTS\nBuilt a CLI tool in Python and SQLite for local notes."
    out = extract_resume_heuristic(minimal)
    assert out.education == []
    assert out.awards == []
    assert len(out.projects) == 1


def test_rejects_unsupported_file_extension() -> None:
    with pytest.raises(ResumeParseError):
        extract_text_from_bytes("resume.exe", b"binary-content-here-1234567890")
