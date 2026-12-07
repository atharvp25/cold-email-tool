# Plain-English purpose:
# Scans git-tracked files to verify `.env`, CVs, and secret API keys (Groq `gsk_`,
# OpenAI `sk-`, Google `AIza`, Mongo SRV credentials, private keys) never get committed.

from __future__ import annotations

import re
import subprocess
import sys
from pathlib import Path

SECRET_PATTERNS = [
    ("Groq API Key", re.compile(r"\bgsk_[A-Za-z0-9]{20,}\b")),
    ("OpenAI API Key", re.compile(r"\bsk-(?:proj-)?[A-Za-z0-9_-]{20,}\b")),
    ("Google API Key", re.compile(r"\bAIza[0-9A-Za-z_-]{30,}\b")),
    ("MongoDB SRV Password", re.compile(r"mongodb\+srv://[^/\s:@]+:[^@\s<>]+@")),
    ("Private Key Block", re.compile(r"-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----")),
]

FORBIDDEN_TRACKED_FILES = {".env", ".env.local", ".env.production"}
ALLOWED_SAMPLE_DOCS = {"data/sample_cv/sample_student_cv.pdf"}


def scan_repository(repo_root: Path) -> list[str]:
    """Return list of secret findings across git-tracked files."""
    proc = subprocess.run(
        ["git", "ls-files"],
        cwd=str(repo_root),
        capture_output=True,
        text=True,
        check=True,
    )
    findings: list[str] = []
    for rel in proc.stdout.splitlines():
        rel_clean = rel.strip()
        if not rel_clean:
            continue
        path = repo_root / rel_clean
        if path.name in FORBIDDEN_TRACKED_FILES:
            findings.append(f"FORBIDDEN_FILE: {rel_clean} is tracked by Git!")
            continue
        if path.suffix.lower() in {".pdf", ".docx"}:
            if rel_clean.replace("\\", "/") in ALLOWED_SAMPLE_DOCS:
                continue
            findings.append(f"PERSONAL_DOC: {rel_clean} (PDF/DOCX CV must not be tracked)")
            continue
        if not path.is_file():
            continue
        try:
            content = path.read_text(encoding="utf-8", errors="ignore")
        except OSError:
            continue
        for label, pattern in SECRET_PATTERNS:
            for match in pattern.finditer(content):
                findings.append(f"{label} detected in {rel_clean}: {match.group(0)[:8]}***")
    return findings


def main() -> int:
    root = Path(sys.argv[1]).resolve() if len(sys.argv) > 1 else Path(__file__).resolve().parents[2]
    findings = scan_repository(root)
    if findings:
        print("SECRET SCAN FAILED:")
        for item in findings:
            print(f"  - {item}")
        return 1
    print("Secret scan passed: 0 leaked keys or forbidden files in git index.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())

