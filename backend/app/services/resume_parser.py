# Plain-English purpose:
# Extracts plain text from PDF (`pypdf`) and DOCX (`python-docx`, including tables),
# parses structured student facts through `llm.generate(prompt, schema)`, and falls
# back transparently to a deterministic section/regex parser when no LLM is available.

from __future__ import annotations

import io
import re
from dataclasses import dataclass
from typing import Literal

from docx import Document as DocxDocument
from pypdf import PdfReader

from app.llm import UnifiedLLMClient, llm
from app.models.profile import FactItem, FactSource, ResumeFacts
from app.schemas.profile import ResumeLLMOutput

MAX_RESUME_BYTES = 5 * 1024 * 1024  # 5 MB

SECTION_PATTERNS: list[tuple[str, re.Pattern[str]]] = [
    ("education", re.compile(r"^(?:education|academics?|academic\s+background|qualifications?)\b", re.I)),
    ("experience", re.compile(r"^(?:work\s+experience|experience|internships?|employment|professional\s+experience)\b", re.I)),
    ("projects", re.compile(r"^(?:projects?|academic\s+projects?|key\s+projects?|personal\s+projects?)\b", re.I)),
    ("skills", re.compile(r"^(?:technical\s+skills?|skills?|technologies|tech\s+stack|core\s+competencies)\b", re.I)),
    ("awards", re.compile(r"^(?:achievements?|awards?|honors?|honours?|certifications?|competitions?)\b", re.I)),
    ("interests", re.compile(r"^(?:interests?|hobbies|extracurriculars?|activities|positions?\s+of\s+responsibility)\b", re.I)),
]

KNOWN_SKILL_TOKENS = [
    "Python",
    "FastAPI",
    "Django",
    "Flask",
    "React",
    "TypeScript",
    "JavaScript",
    "Next.js",
    "Node.js",
    "Tailwind",
    "MongoDB",
    "PostgreSQL",
    "Redis",
    "Docker",
    "Kubernetes",
    "AWS",
    "GCP",
    "Git",
    "Linux",
    "PyTorch",
    "LangChain",
    "LLM",
    "RAG",
    "OpenAI",
    "Go",
    "Rust",
    "C++",
    "Java",
    "SQL",
    "GraphQL",
]


class ResumeParseError(ValueError):
    """Raised when an uploaded CV file is unsupported, oversized, or unreadable."""


@dataclass
class ParsedResumeResult:
    """Structured CV facts alongside transparent provenance metadata."""

    raw_text: str
    resume_facts: ResumeFacts
    method: Literal["llm", "heuristic"]
    warning: str | None = None


def extract_text_from_bytes(filename: str, content: bytes) -> str:
    """Extract plain text from `.pdf` or `.docx` file bytes."""
    if not content:
        raise ResumeParseError("Uploaded file is empty.")
    if len(content) > MAX_RESUME_BYTES:
        raise ResumeParseError("Resume file exceeds 5 MB limit.")

    lower_name = (filename or "").lower().strip()
    if lower_name.endswith(".pdf"):
        try:
            reader = PdfReader(io.BytesIO(content))
            pages = [(page.extract_text() or "").strip() for page in reader.pages]
            text = "\n".join(p for p in pages if p)
        except Exception as exc:  # noqa: BLE001
            raise ResumeParseError(f"Could not read PDF file: {exc}") from exc
    elif lower_name.endswith(".docx"):
        try:
            doc = DocxDocument(io.BytesIO(content))
            lines: list[str] = [p.text.strip() for p in doc.paragraphs if p.text.strip()]
            for table in doc.tables:
                for row in table.rows:
                    cells = [c.text.strip().replace("\n", " ") for c in row.cells if c.text.strip()]
                    dedup_cells: list[str] = []
                    for c in cells:
                        if c not in dedup_cells:
                            dedup_cells.append(c)
                    if dedup_cells:
                        lines.append(" | ".join(dedup_cells))
            text = "\n".join(lines)
        except Exception as exc:  # noqa: BLE001
            raise ResumeParseError(f"Could not read DOCX file: {exc}") from exc
    else:
        raise ResumeParseError("Unsupported file format. Please upload a PDF or DOCX resume.")

    cleaned = re.sub(r"[ \t]+", " ", text).strip()
    if len(cleaned) < 25:
        raise ResumeParseError(
            "Could not extract readable text from this file (it may be an image-only scan)."
        )
    return cleaned


def _clean_bullet(line: str) -> str:
    return re.sub(r"^[\s•●▪◦\-–—*]+", "", line).strip()


def extract_resume_heuristic(raw_text: str) -> ResumeLLMOutput:
    """Deterministic regex & section-heading fallback parser when LLM is unavailable."""
    buckets: dict[str, list[str]] = {
        "education": [],
        "experience": [],
        "projects": [],
        "skills": [],
        "awards": [],
        "interests": [],
    }
    current_section: str | None = None

    for raw_line in raw_text.splitlines():
        line = _clean_bullet(raw_line)
        if not line:
            continue

        # Check if this line is a section header (short heading line)
        matched_header: str | None = None
        stripped_header = line.rstrip(":").strip()
        if len(stripped_header) <= 42:
            for sec_name, pattern in SECTION_PATTERNS:
                if pattern.match(stripped_header):
                    matched_header = sec_name
                    break
        if matched_header is not None:
            current_section = matched_header
            # Handle inline `Skills: Python, FastAPI, React` on same header line
            if ":" in line:
                after_colon = line.split(":", 1)[1].strip()
                if after_colon:
                    _append_section_item(buckets, current_section, after_colon)
            continue

        if current_section is not None:
            _append_section_item(buckets, current_section, line)
        else:
            # Headerless top lines: catch explicit degree/institute lines
            if re.search(
                r"\b(B\.?\s*Tech|B\.?\s*E\.?|M\.?\s*Tech|B\.?\s*Sc|Computer Science|IIT|BITS|NIT|IIIT|University|Institute of Technology|College)\b",
                line,
                re.I,
            ):
                _append_section_item(buckets, "education", line)

    # Supplement skills if section parser found none, strictly matching verbatim tokens
    if not buckets["skills"]:
        for tok in KNOWN_SKILL_TOKENS:
            if re.search(rf"(?<![A-Za-z0-9]){re.escape(tok)}(?![A-Za-z0-9])", raw_text, re.I):
                buckets["skills"].append(tok)

    return ResumeLLMOutput(
        education=buckets["education"][:8],
        experience=buckets["experience"][:10],
        projects=buckets["projects"][:10],
        skills=buckets["skills"][:25],
        awards=buckets["awards"][:8],
        interests=buckets["interests"][:8],
    )


def _append_section_item(buckets: dict[str, list[str]], section: str, line: str) -> None:
    if section == "skills":
        raw_parts = re.split(r"[,;|•]+", line)
        for part in raw_parts:
            clean = re.sub(r"^[A-Za-z /&-]{2,20}:\s*", "", part).strip()
            if 1 < len(clean) <= 45 and clean not in buckets["skills"]:
                buckets["skills"].append(clean)
        return

    if 4 <= len(line) <= 240 and line not in buckets[section]:
        buckets[section].append(line)


def _to_fact_items(
    values: list[str],
    prefix: str,
    source: FactSource = "resume",
) -> list[FactItem]:
    seen: set[str] = set()
    items: list[FactItem] = []
    for raw in values:
        clean = (raw or "").strip()
        if not clean or clean.lower() in seen:
            continue
        seen.add(clean.lower())
        items.append(
            FactItem(
                id=f"{prefix}_{len(items) + 1}",
                text=clean,
                source=source,
                removed=False,
            )
        )
    return items


def build_resume_facts(extracted: ResumeLLMOutput) -> ResumeFacts:
    """Convert raw string lists into ID-tagged `FactItem` collections."""
    return ResumeFacts(
        education=_to_fact_items(extracted.education, "res_edu"),
        experience=_to_fact_items(extracted.experience, "res_exp"),
        projects=_to_fact_items(extracted.projects, "res_proj"),
        skills=_to_fact_items(extracted.skills, "res_skl"),
        awards=_to_fact_items(extracted.awards, "res_awd"),
        interests=_to_fact_items(extracted.interests, "res_int"),
    )


async def parse_resume_document(
    filename: str,
    content: bytes,
    llm_client: UnifiedLLMClient | None = None,
) -> ParsedResumeResult:
    """Parse PDF/DOCX bytes into structured `ResumeFacts` using LLM with regex fallback."""
    raw_text = extract_text_from_bytes(filename, content)
    client = llm_client or llm

    prompt = (
        "Extract structured background facts strictly from the student resume text below.\n"
        "HARD RULES:\n"
        "1. NEVER invent colleges, companies, metrics, dates, skills, or awards not explicitly present.\n"
        "2. Keep each bullet concise and factual (under 180 characters).\n"
        "3. Leave any missing category as an empty array [].\n\n"
        f"RESUME TEXT:\n{raw_text[:12000]}"
    )

    output, meta = await client.generate_with_meta(
        prompt=prompt,
        schema=ResumeLLMOutput,
        fallback_builder=lambda: extract_resume_heuristic(raw_text),
        system_prompt=(
            "You are a strict resume fact extractor. Return ONLY valid JSON matching "
            "ResumeLLMOutput with verbatim facts from the provided text."
        ),
    )

    is_heuristic = meta.provider_used == "template_fallback"
    warning: str | None = None
    if is_heuristic:
        if meta.fell_back:
            warning = (
                "LLM extraction failed or hit a rate limit; used deterministic regex/section "
                "fallback instead. Please review your extracted facts carefully."
            )
        else:
            warning = (
                "No LLM key configured; used deterministic regex/section parser. "
                "Review and edit any facts below before confirming."
            )

    return ParsedResumeResult(
        raw_text=raw_text,
        resume_facts=build_resume_facts(output),
        method="heuristic" if is_heuristic else "llm",
        warning=warning,
    )
