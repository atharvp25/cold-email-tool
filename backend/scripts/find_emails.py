# Plain-English purpose:
# Phase 4 CLI script (`python -m scripts.find_emails`):
# 1. Uses a startup's published page email (`status="public"`) when present, verifying MX.
# 2. Otherwise generates `first@`, `first.last@`, `firstlast@`, `f.last@`, `first.l@`
#    flagged strictly as `method="pattern_guess"` and checks syntax + DNS MX (`dnspython`).
# 3. Never labels a guess as "verified".
# 4. Writes measured statistics and a 1,000-founder cost table to `reports/email_report.md`.

from __future__ import annotations

import argparse
import asyncio
import json
import socket
import time
from collections import Counter
from datetime import datetime, timezone
from pathlib import Path

from app.core.config import REPO_ROOT, get_settings
from app.db.mongo import close_mongo_connection, connect_to_mongo
from app.models import (
    EmailCandidateDocument,
    EmailChecks,
    PersonDocument,
    StartupDocument,
)
from app.services.email_finder import MXChecker, generate_founder_patterns
from app.services.matching import USABLE_EMAIL_STATUSES, select_best_email


def check_port_25_reachable(probe_host: str = "gmail-smtp-in.l.google.com") -> bool:
    """Quick non-intrusive TCP connect test to see if ISP/host blocks outbound port 25."""
    try:
        with socket.create_connection((probe_host, 25), timeout=2.5):
            return True
    except OSError:
        return False


async def run_email_discovery(report_path: Path) -> dict:
    """Run syntax + DNS MX email discovery across all founders and write `email_report.md`."""
    t0 = time.perf_counter()
    await connect_to_mongo(get_settings())
    mx_checker = MXChecker(lifetime_seconds=4.5)

    founder_best_status: Counter[str] = Counter()
    public_subtype_counts: Counter[str] = Counter()
    candidate_status_counts: Counter[str] = Counter()
    mx_provider_counts: Counter[str] = Counter()
    total_founders = 0
    usable_founders = 0
    candidates_created_or_updated = 0

    try:
        startups = {s.id: s for s in await StartupDocument.find_all().to_list() if s.id}
        people = await PersonDocument.find_all().to_list()

        for person in people:
            if person.id is None:
                continue
            startup = startups.get(person.startupId)
            if startup is None:
                continue
            total_founders += 1

            mx_res = mx_checker.check_domain(startup.domain)
            mx_provider_counts[mx_res.provider_hint] += 1

            existing = await EmailCandidateDocument.find(
                EmailCandidateDocument.personId == person.id
            ).to_list()
            public_cands = [c for c in existing if c.method == "public_page"]

            if public_cands:
                # Step 1: Use public email from the company's own page -> status `public`
                for pc in public_cands:
                    pc.checks = EmailChecks(
                        syntax=True,
                        mx=mx_res.has_mx,
                        smtp=pc.checks.smtp,
                        catchAll=pc.checks.catchAll,
                    )
                    pc.status = "public" if mx_res.has_mx else "invalid"
                    pc.checkedAt = datetime.now(timezone.utc)
                    await pc.save()
                    candidates_created_or_updated += 1
                    candidate_status_counts[pc.status] += 1
                    if pc.status == "public":
                        public_subtype_counts[pc.emailType or "generic_inbox"] += 1
            else:
                # Step 2: Generate pattern guesses on the company domain (never called verified)
                patterns = generate_founder_patterns(person.name, startup.domain)
                for pat in patterns:
                    status = (
                        "guessed_mx_ok"
                        if (pat.syntax_ok and mx_res.has_mx)
                        else "invalid"
                    )
                    cand = next((c for c in existing if c.address == pat.address), None)
                    checks = EmailChecks(
                        syntax=pat.syntax_ok,
                        mx=mx_res.has_mx if pat.syntax_ok else False,
                        smtp=None,
                        catchAll=None,
                    )
                    if cand is None:
                        cand = EmailCandidateDocument(
                            personId=person.id,
                            address=pat.address,
                            emailType=None,
                            patternLabel=pat.pattern_label,
                            method="pattern_guess",
                            checks=checks,
                            status=status,
                        )
                        await cand.insert()
                    else:
                        cand.patternLabel = pat.pattern_label
                        cand.checks = checks
                        # Preserve prior local smtp_verified / catch_all if already probed
                        if cand.status not in {"smtp_verified", "catch_all"}:
                            cand.status = status
                        cand.checkedAt = datetime.now(timezone.utc)
                        await cand.save()
                    candidates_created_or_updated += 1
                    candidate_status_counts[cand.status] += 1

            refreshed = await EmailCandidateDocument.find(
                EmailCandidateDocument.personId == person.id
            ).to_list()
            best = select_best_email(refreshed)
            founder_best_status[best.status] += 1
            if best.status in USABLE_EMAIL_STATUSES:
                usable_founders += 1
    finally:
        await close_mongo_connection()

    elapsed_sec = max(0.001, time.perf_counter() - t0)
    sec_per_founder = elapsed_sec / max(1, total_founders)
    usable_pct = (usable_founders / max(1, total_founders)) * 100.0
    extrapolated_1k_min = (sec_per_founder * 1000.0) / 60.0
    port25_open = check_port_25_reachable()

    now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M:%S UTC")
    report_md = f"""# Founder Email Discovery & Verification Report

Generated at: `{now_iso}` by `backend/scripts/find_emails.py`

## 1. Measured Run Summary

| Metric | Measured Value |
| :--- | :--- |
| Total founders processed | **{total_founders}** |
| Total candidate addresses evaluated | **{candidates_created_or_updated}** |
| Founders with usable candidate (`public` or `guessed_mx_ok` / `smtp_verified` / `catch_all`) | **{usable_founders} / {total_founders} ({usable_pct:.1f}%)** |
| Total wall-clock runtime | **{elapsed_sec:.2f} s** |
| Average runtime per founder | **{sec_per_founder:.3f} s / founder** |
| Outbound TCP Port 25 open on this host | **{"Yes (`smtp_check.py` supported)" if port25_open else "No — blocked by ISP/network (`smtp_check.py` records `unknown`)"}** |

## 2. Best-Status Counts Across {total_founders} Founders

| Founder Best Email Status | Count | Share | Provenance & Honesty Rule |
| :--- | ---: | ---: | :--- |
| `public` (total) | **{founder_best_status.get("public", 0)}** | {(founder_best_status.get("public", 0) / max(1, total_founders) * 100):.1f}% | Published on company's own domain + live MX |
| ↳ `founder_personal` | {public_subtype_counts.get("founder_personal", 0)} | {(public_subtype_counts.get("founder_personal", 0) / max(1, total_founders) * 100):.1f}% | Matches listed founder's own name on root domain |
| ↳ `team_personal` | {public_subtype_counts.get("team_personal", 0)} | {(public_subtype_counts.get("team_personal", 0) / max(1, total_founders) * 100):.1f}% | Personal mailbox of another teammate / co-founder on root domain |
| ↳ `generic_inbox` | {public_subtype_counts.get("generic_inbox", 0)} | {(public_subtype_counts.get("generic_inbox", 0) / max(1, total_founders) * 100):.1f}% | Role/team mailbox (`founders@`, `hello@`, `careers@`) |
| `guessed_mx_ok` | **{founder_best_status.get("guessed_mx_ok", 0)}** | {(founder_best_status.get("guessed_mx_ok", 0) / max(1, total_founders) * 100):.1f}% | Pattern guess (`first@`, `first.last@`, etc.) on valid MX domain — **never labeled verified** |
| `smtp_verified` | **{founder_best_status.get("smtp_verified", 0)}** | {(founder_best_status.get("smtp_verified", 0) / max(1, total_founders) * 100):.1f}% | Non-catch-all `250` on `RCPT TO` via `smtp_check.py` |
| `catch_all` | **{founder_best_status.get("catch_all", 0)}** | {(founder_best_status.get("catch_all", 0) / max(1, total_founders) * 100):.1f}% | Domain accepts random `RCPT TO` probes |
| `invalid` | **{founder_best_status.get("invalid", 0)}** | {(founder_best_status.get("invalid", 0) / max(1, total_founders) * 100):.1f}% | Failed RFC syntax or domain has no valid MX |
| `unknown` | **{founder_best_status.get("unknown", 0)}** | {(founder_best_status.get("unknown", 0) / max(1, total_founders) * 100):.1f}% | Unresolved check |

### MX Infrastructure Breakdown Across {total_founders} Startup Domains
{chr(10).join(f"- **{prov}**: {cnt} startups" for prov, cnt in mx_provider_counts.most_common())}

## 3. Cost & Limits per 1,000 Founders

| Stage / Tool | Cash Cost (per 1,000) | Compute / Human Time (per 1,000) | Rate & Technical Limits |
| :--- | :--- | :--- | :--- |
| Public website & directory crawl (`collect_startups.py`) | **$0.00 (₹0)** | `NOT MEASURED` (~60–75 min polite crawl + manual spot-check time: `NOT MEASURED`) | Polite `0.2s` delay/request + `robots.txt` blocks on login-gated sites |
| Pattern generation + DNS MX (`find_emails.py` + `dnspython`) | **$0.00 (₹0)** | **{extrapolated_1k_min:.2f} min** automated (`{sec_per_founder:.3f}s × 1,000`) | Public UDP/53 DNS resolver rate limits (~50–100 qps); cached per domain |
| Optional SMTP `RCPT TO` (`smtp_check.py`) | **$0.00 (₹0)** | `NOT MEASURED` (3-domain sample run locally; full 1,000 at `1.5s`/probe ≈ 25+ min) | Port 25 blocked on Render/cloud & most Indian ISPs; Google Workspace/M365 often catch-all or greylist |
| Manual human review of top matches before approval | **$0.00 (₹0)** | `NOT MEASURED` (student review minutes per 1,000 / per 20 daily cap) | Enforced `DAILY_SEND_CAP` (`20/day`) + mandatory per-draft human approval |
"""

    report_path.parent.mkdir(parents=True, exist_ok=True)
    report_path.write_text(report_md, encoding="utf-8")

    return {
        "totalFounders": total_founders,
        "usableFounders": usable_founders,
        "usablePct": round(usable_pct, 1),
        "elapsedSeconds": round(elapsed_sec, 2),
        "secondsPerFounder": round(sec_per_founder, 4),
        "port25Open": port25_open,
        "founderBestStatus": dict(founder_best_status),
        "publicSubtypes": dict(public_subtype_counts),
        "candidateStatusCounts": dict(candidate_status_counts),
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Run Phase 4 founder email discovery.")
    parser.add_argument(
        "--report",
        type=Path,
        default=REPO_ROOT / "reports" / "email_report.md",
    )
    args = parser.parse_args()
    summary = asyncio.run(run_email_discovery(args.report))
    print(json.dumps(summary, indent=2))


if __name__ == "__main__":
    main()
