# Plain-English purpose:
# Generates synthetic Indian CS student resumes (both valid PDF bytes and DOCX bytes
# with tables) in memory so pytest tests Phase 2 & Phase 3 without committing personal CVs.

from __future__ import annotations

import io

from docx import Document as DocxDocument

SYNTHETIC_RESUME_LINES = [
    "Aarav Deshmukh",
    "Email: aarav.student@example.org | Bengaluru, India",
    "EDUCATION",
    "B.Tech in Computer Science and Engineering, IIT Delhi (2023 - 2027), CGPA 8.9/10",
    "EXPERIENCE",
    "Backend Engineering Intern at Swiggy (May 2026 - Jul 2026): Built async FastAPI microservices reducing p95 latency by 28%.",
    "Open Source Contributor at Hoppscotch: Improved TypeScript API request runner.",
    "PROJECTS",
    "DocPilot: Built an LLM document Q&A pipeline using Python, FastAPI, React, TypeScript, and MongoDB.",
    "QueueWatch: Distributed Docker log monitor with WebSockets.",
    "TECHNICAL SKILLS",
    "Languages & Frameworks: Python, FastAPI, TypeScript, React, SQL, Docker, MongoDB, LLM",
    "ACHIEVEMENTS",
    "Finalist, Smart India Hackathon 2025",
    "INTERESTS",
    "Long-distance running, open-source developer tools, collegiate quizzing",
]


def build_synthetic_docx_bytes() -> bytes:
    """Create an in-memory `.docx` resume containing both paragraphs and an education table."""
    doc = DocxDocument()
    doc.add_paragraph("Aarav Deshmukh")
    doc.add_paragraph("EDUCATION")
    table = doc.add_table(rows=1, cols=3)
    cells = table.rows[0].cells
    cells[0].text = "B.Tech Computer Science"
    cells[1].text = "IIT Delhi"
    cells[2].text = "2023 - 2027"

    for line in SYNTHETIC_RESUME_LINES[4:]:
        doc.add_paragraph(line)

    buf = io.BytesIO()
    doc.save(buf)
    return buf.getvalue()


def _pdf_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")


def build_synthetic_pdf_bytes(lines: list[str] | None = None) -> bytes:
    """Construct a valid single-page PDF in pure Python readable by `pypdf.PdfReader`."""
    content_lines = lines or SYNTHETIC_RESUME_LINES
    stream_cmds = ["BT", "/F1 10 Tf", "50 760 Td", "14 TL"]
    for idx, line in enumerate(content_lines):
        escaped = _pdf_escape(line)
        if idx == 0:
            stream_cmds.append(f"({escaped}) Tj")
        else:
            stream_cmds.append(f"T* ({escaped}) Tj")
    stream_cmds.append("ET")
    stream_bytes = "\n".join(stream_cmds).encode("latin-1", errors="replace")

    objects: list[bytes] = [
        b"1 0 obj\n<< /Type /Catalog /Pages 2 0 R >>\nendobj\n",
        b"2 0 obj\n<< /Type /Pages /Kids [3 0 R] /Count 1 >>\nendobj\n",
        (
            b"3 0 obj\n<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] "
            b"/Resources << /Font << /F1 4 0 R >> >> /Contents 5 0 R >>\nendobj\n"
        ),
        b"4 0 obj\n<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>\nendobj\n",
        (
            f"5 0 obj\n<< /Length {len(stream_bytes)} >>\nstream\n".encode("ascii")
            + stream_bytes
            + b"\nendstream\nendobj\n"
        ),
    ]

    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for obj in objects:
        offsets.append(len(out))
        out.extend(obj)

    xref_pos = len(out)
    out.extend(f"xref\n0 {len(objects) + 1}\n".encode("ascii"))
    out.extend(b"0000000000 65535 f \n")
    for off in offsets[1:]:
        out.extend(f"{off:010d} 00000 n \n".encode("ascii"))

    out.extend(
        (
            f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
            f"startxref\n{xref_pos}\n%%EOF\n"
        ).encode("ascii")
    )
    return bytes(out)
