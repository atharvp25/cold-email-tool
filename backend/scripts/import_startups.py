# Plain-English purpose:
# Validates `data/startups.csv` row-by-row, rejects duplicates/invalid URLs/forbidden
# sources (like LinkedIn)/malformed fields with explicit reasons, and imports clean
# rows into MongoDB (`startups`, `people`, and `public` `emailCandidates`).

from __future__ import annotations

import argparse
import asyncio
import csv
import json
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import Path
from urllib.parse import urlparse

from app.core.config import REPO_ROOT, get_settings
from app.core.demo_mode import is_valid_email_syntax
from app.db.mongo import close_mongo_connection, connect_to_mongo
from app.models import (
    EmailCandidateDocument,
    EmailChecks,
    FounderBackground,
    PersonDocument,
    StartupDocument,
)

REQUIRED_COLUMNS = (
    "name",
    "website",
    "domain",
    "sector",
    "city",
    "stage",
    "description",
    "why_i_would_join",
    "founder_name",
    "founder_role",
    "source_url",
    "collected_at",
)

FORBIDDEN_SOURCE_DOMAINS = (
    "linkedin.com",
    "crunchbase.com",
    "pitchbook.com",
    "tracxn.com",
)

SHARED_PLATFORM_DOMAINS = (
    "play.google.com",
    "apps.apple.com",
    "github.com",
    "notion.site",
    "linktr.ee",
)


@dataclass
class RejectedRow:
    """Details of a CSV row rejected during import validation."""

    row_number: int
    name: str
    domain: str
    reason: str


@dataclass
class ValidatedStartupRow:
    """Normalized, verified row ready for MongoDB upsert."""

    name: str
    website: str
    domain: str
    sector: list[str]
    city: str
    stage: str
    team_size: int | None
    description: str
    why_i_would_join: str
    hiring_signal: str | None
    founder_name: str
    founder_role: str
    founder_education: list[str]
    founder_past_companies: list[str]
    source_url: str
    source_name: str
    public_email: str | None
    email_type: str | None
    collected_at: datetime


@dataclass
class ImportValidationReport:
    """Summary returned by CSV validation and database import."""

    rows_read: int = 0
    rows_accepted: int = 0
    rows_rejected: int = 0
    accepted: list[ValidatedStartupRow] = field(default_factory=list)
    rejected: list[RejectedRow] = field(default_factory=list)
    startups_upserted: int = 0
    people_upserted: int = 0
    public_emails_upserted: int = 0
    email_type_counts: dict[str, int] = field(
        default_factory=lambda: {
            "generic_inbox": 0,
            "founder_personal": 0,
            "team_personal": 0,
            "blank": 0,
        }
    )

    def to_summary_dict(self) -> dict:
        return {
            "rowsRead": self.rows_read,
            "rowsAccepted": self.rows_accepted,
            "rowsRejected": self.rows_rejected,
            "startupsUpserted": self.startups_upserted,
            "peopleUpserted": self.people_upserted,
            "publicEmailsUpserted": self.public_emails_upserted,
            "emailTypeCounts": self.email_type_counts,
            "rejectedDetails": [
                {
                    "rowNumber": r.row_number,
                    "name": r.name,
                    "domain": r.domain,
                    "reason": r.reason,
                }
                for r in self.rejected
            ],
        }


def normalize_domain_str(raw: str) -> str:
    """Normalize URL or domain string to lowercase root host without www."""
    val = (raw or "").strip().lower()
    if "://" in val:
        val = urlparse(val).netloc
    val = val.split("/")[0].split(":")[0]
    if val.startswith("www."):
        val = val[4:]
    return val


def is_valid_http_url(url: str) -> bool:
    """Return True if URL uses http/https and has a valid domain host."""
    parsed = urlparse((url or "").strip())
    return parsed.scheme in ("http", "https") and "." in (parsed.netloc or "")


def split_semicolon_list(raw: str | None) -> list[str]:
    """Split semicolon-delimited CSV cells cleanly, dropping blanks."""
    if not raw:
        return []
    out: list[str] = []
    for item in raw.split(";"):
        clean = item.strip()
        if clean and clean not in out:
            out.append(clean)
    return out


def infer_source_name(source_url: str, startup_domain: str) -> str:
    """Human-readable label for where the row was collected."""
    src_host = normalize_domain_str(source_url)
    if "ycombinator.com" in src_host:
        return "Y Combinator Directory"
    if "peakxv.com" in src_host:
        return "Peak XV Portfolio"
    if "surgeahead.com" in src_host:
        return "Peak XV Surge"
    if "stellarisvp.com" in src_host:
        return "Stellaris VP Portfolio"
    if src_host == startup_domain or src_host.endswith(f".{startup_domain}"):
        return "Company Website"
    return src_host or "Public Directory"


def validate_csv_rows(raw_rows: list[dict[str, str]]) -> ImportValidationReport:
    """Pure, deterministic validator for CSV startup rows with domain deduplication."""
    report = ImportValidationReport(rows_read=len(raw_rows))
    seen_domains: set[str] = set()

    for idx, row in enumerate(raw_rows, start=2):  # Row 1 is CSV header
        name = (row.get("name") or "").strip()
        raw_domain = (row.get("domain") or "").strip()
        domain = normalize_domain_str(raw_domain)

        # 1. Check required non-empty fields
        missing_col = next(
            (col for col in REQUIRED_COLUMNS if not (row.get(col) or "").strip()),
            None,
        )
        if missing_col is not None:
            report.rejected.append(
                RejectedRow(idx, name, domain, f"missing_required_field:{missing_col}")
            )
            continue

        website = (row.get("website") or "").strip()
        source_url = (row.get("source_url") or "").strip()

        # 2. Validate URLs
        if not is_valid_http_url(website):
            report.rejected.append(RejectedRow(idx, name, domain, "invalid_url:website"))
            continue
        if not is_valid_http_url(source_url):
            report.rejected.append(RejectedRow(idx, name, domain, "invalid_url:source_url"))
            continue

        # 3. Enforce forbidden source domains (never LinkedIn or gated scrapers)
        src_host = normalize_domain_str(source_url)
        if any(bad in src_host for bad in FORBIDDEN_SOURCE_DOMAINS):
            report.rejected.append(
                RejectedRow(idx, name, domain, f"forbidden_source_domain:{src_host}")
            )
            continue

        # 4. Validate domain and consistency with website
        website_domain = normalize_domain_str(website)
        if not domain or "." not in domain:
            report.rejected.append(RejectedRow(idx, name, domain, "invalid_domain"))
            continue
        if domain in SHARED_PLATFORM_DOMAINS:
            report.rejected.append(RejectedRow(idx, name, domain, f"shared_platform_domain:{domain}"))
            continue
        if website_domain != domain and not website_domain.endswith(f".{domain}"):
            report.rejected.append(
                RejectedRow(
                    idx,
                    name,
                    domain,
                    f"domain_mismatch:website={website_domain},domain={domain}",
                )
            )
            continue

        # 5. Deduplicate by domain
        if domain in seen_domains:
            report.rejected.append(RejectedRow(idx, name, domain, "duplicate_domain"))
            continue

        # 6. Optional team_size integer check
        raw_team = (row.get("team_size") or "").strip()
        team_size: int | None = None
        if raw_team:
            if not raw_team.isdigit() or int(raw_team) <= 0:
                report.rejected.append(
                    RejectedRow(idx, name, domain, f"invalid_team_size:{raw_team}")
                )
                continue
            team_size = int(raw_team)

        # 7. Optional public_email + email_type validation (never guess; blank -> None)
        raw_email = (row.get("public_email") or "").strip().lower()
        raw_email_type = (row.get("email_type") or "").strip().lower()
        public_email: str | None = None
        email_type: str | None = None
        if raw_email:
            if not is_valid_email_syntax(raw_email):
                report.rejected.append(
                    RejectedRow(idx, name, domain, f"invalid_public_email:{raw_email}")
                )
                continue
            if raw_email_type not in ("generic_inbox", "founder_personal", "team_personal"):
                report.rejected.append(
                    RejectedRow(
                        idx,
                        name,
                        domain,
                        f"invalid_email_type_for_public_email:{raw_email_type or 'blank'}",
                    )
                )
                continue
            public_email = raw_email
            email_type = raw_email_type
        else:
            if raw_email_type:
                report.rejected.append(
                    RejectedRow(
                        idx,
                        name,
                        domain,
                        f"email_type_must_be_blank_when_no_email:{raw_email_type}",
                    )
                )
                continue

        # 8. Validate collected_at date
        raw_date = (row.get("collected_at") or "").strip()
        try:
            dt = datetime.fromisoformat(raw_date)
            if dt.tzinfo is None:
                dt = dt.replace(tzinfo=timezone.utc)
        except ValueError:
            report.rejected.append(
                RejectedRow(idx, name, domain, f"invalid_collected_at:{raw_date}")
            )
            continue

        sectors = split_semicolon_list(row.get("sector"))
        if not sectors:
            report.rejected.append(RejectedRow(idx, name, domain, "missing_required_field:sector"))
            continue

        seen_domains.add(domain)
        report.accepted.append(
            ValidatedStartupRow(
                name=name,
                website=website,
                domain=domain,
                sector=sectors,
                city=(row.get("city") or "").strip(),
                stage=(row.get("stage") or "").strip(),
                team_size=team_size,
                description=(row.get("description") or "").strip(),
                why_i_would_join=(row.get("why_i_would_join") or "").strip(),
                hiring_signal=(row.get("hiring_signal") or "").strip() or None,
                founder_name=(row.get("founder_name") or "").strip(),
                founder_role=(row.get("founder_role") or "").strip(),
                founder_education=split_semicolon_list(row.get("founder_education")),
                founder_past_companies=split_semicolon_list(row.get("founder_past_companies")),
                source_url=source_url,
                source_name=infer_source_name(source_url, domain),
                public_email=public_email,
                email_type=email_type,
                collected_at=dt,
            )
        )
        bucket = email_type if email_type else "blank"
        report.email_type_counts[bucket] = report.email_type_counts.get(bucket, 0) + 1

    report.rows_accepted = len(report.accepted)
    report.rows_rejected = len(report.rejected)
    return report


def load_csv_file(csv_path: Path) -> list[dict[str, str]]:
    """Read CSV rows into dictionaries."""
    with csv_path.open("r", encoding="utf-8", newline="") as f:
        reader = csv.DictReader(f)
        return list(reader)


async def import_csv_to_mongo(csv_path: Path) -> ImportValidationReport:
    """Validate CSV rows and upsert startups, founders, and public emails into MongoDB."""
    raw_rows = load_csv_file(csv_path)
    report = validate_csv_rows(raw_rows)

    await connect_to_mongo(get_settings())
    try:
        for item in report.accepted:
            startup = await StartupDocument.find_one(StartupDocument.domain == item.domain)
            if startup is None:
                startup = StartupDocument(
                    name=item.name,
                    website=item.website,
                    domain=item.domain,
                    sector=item.sector,
                    city=item.city,
                    stage=item.stage,
                    teamSize=item.team_size,
                    description=item.description,
                    whyIWouldJoin=item.why_i_would_join,
                    hiringSignal=item.hiring_signal,
                    sourceUrl=item.source_url,
                    sourceName=item.source_name,
                    collectedAt=item.collected_at,
                )
                await startup.insert()
            else:
                startup.name = item.name
                startup.website = item.website
                startup.sector = item.sector
                startup.city = item.city
                startup.stage = item.stage
                startup.teamSize = item.team_size
                startup.description = item.description
                startup.whyIWouldJoin = item.why_i_would_join
                startup.hiringSignal = item.hiring_signal
                startup.sourceUrl = item.source_url
                startup.sourceName = item.source_name
                startup.collectedAt = item.collected_at
                await startup.save()
            report.startups_upserted += 1

            person = await PersonDocument.find_one(
                PersonDocument.startupId == startup.id,
                PersonDocument.name == item.founder_name,
            )
            bg = FounderBackground(
                education=item.founder_education,
                pastCompanies=item.founder_past_companies,
            )
            if person is None:
                person = PersonDocument(
                    startupId=startup.id,
                    name=item.founder_name,
                    role=item.founder_role,
                    background=bg,
                    publicProfileUrl=item.source_url,
                    sourceUrl=item.source_url,
                    collectedAt=item.collected_at,
                )
                await person.insert()
            else:
                person.role = item.founder_role
                person.background = bg
                person.publicProfileUrl = item.source_url
                person.sourceUrl = item.source_url
                person.collectedAt = item.collected_at
                await person.save()
            report.people_upserted += 1

            if item.public_email:
                cand = await EmailCandidateDocument.find_one(
                    EmailCandidateDocument.personId == person.id,
                    EmailCandidateDocument.address == item.public_email,
                )
                typed_email_kind = (
                    "founder_personal"
                    if item.email_type == "founder_personal"
                    else "team_personal"
                    if item.email_type == "team_personal"
                    else "generic_inbox"
                )
                if cand is None:
                    cand = EmailCandidateDocument(
                        personId=person.id,
                        address=item.public_email,
                        emailType=typed_email_kind,
                        patternLabel="published_on_site",
                        method="public_page",
                        checks=EmailChecks(syntax=True, mx=None, smtp=None, catchAll=None),
                        status="public",
                    )
                    await cand.insert()
                else:
                    cand.emailType = typed_email_kind
                    await cand.save()
                report.public_emails_upserted += 1
    finally:
        await close_mongo_connection()

    return report


def main() -> None:
    parser = argparse.ArgumentParser(description="Validate and import data/startups.csv into MongoDB.")
    parser.add_argument(
        "--csv",
        type=Path,
        default=REPO_ROOT / "data" / "startups.csv",
        help="Path to startups.csv",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Validate CSV and print report without writing to MongoDB",
    )
    args = parser.parse_args()

    if args.dry_run:
        report = validate_csv_rows(load_csv_file(args.csv))
    else:
        report = asyncio.run(import_csv_to_mongo(args.csv))

    print(json.dumps(report.to_summary_dict(), indent=2))


if __name__ == "__main__":
    main()
