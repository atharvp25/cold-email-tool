# Plain-English purpose:
# Separate optional local-only script (`python -m scripts.smtp_check`) for polite
# Port-25 `RCPT TO` probing and catch-all detection.
# HARD SAFETY RULES:
#   1. NEVER sends `DATA` or any email body — issues `EHLO`, `MAIL FROM:<>`, `RCPT TO`, `QUIT`.
#   2. Tests a random address first to detect catch-all servers (`status="catch_all"`).
#   3. If outbound TCP Port 25 is blocked (common on home ISPs and cloud hosts), records
#      `checks.smtp = None` (status left honest / `unknown` if unchecked) — NEVER pretends!

from __future__ import annotations

import argparse
import asyncio
import json
import secrets
import smtplib
import socket
import time
from collections import Counter
from datetime import datetime, timezone

from app.core.config import get_settings
from app.db.mongo import close_mongo_connection, connect_to_mongo
from app.models import EmailCandidateDocument, PersonDocument, StartupDocument
from app.services.email_finder import MXChecker
from scripts.find_emails import check_port_25_reachable


def smtp_rcpt_probe(mx_host: str, address: str, timeout: float = 6.0) -> tuple[str, int | None]:
    """Perform an envelope-only `RCPT TO` check without EVER sending `DATA` or a body.

    Returns `("accepted" | "rejected" | "unknown", smtp_code)`.
    """
    try:
        with smtplib.SMTP(host=mx_host, port=25, timeout=timeout) as server:
            server.ehlo_or_helo_if_needed()
            code_mail, _ = server.mail("")
            if code_mail >= 400:
                return "unknown", code_mail
            code_rcpt, _ = server.rcpt(address)
            server.rset()
            if 200 <= code_rcpt < 300:
                return "accepted", code_rcpt
            if code_rcpt in (550, 551, 552, 553, 554):
                return "rejected", code_rcpt
            return "unknown", code_rcpt
    except (OSError, smtplib.SMTPException, socket.timeout):
        return "unknown", None


async def run_smtp_checks(limit_domains: int = 20, delay_seconds: float = 1.5) -> dict:
    """Run polite local Port-25 `RCPT TO` checks with catch-all detection."""
    port25 = check_port_25_reachable()
    outcomes: Counter[str] = Counter()

    await connect_to_mongo(get_settings())
    try:
        cands = await EmailCandidateDocument.find(
            EmailCandidateDocument.method == "pattern_guess"
        ).to_list()

        if not port25:
            # Port 25 blocked: record smtp=None honestly; never fake verification!
            for c in cands:
                c.checks.smtp = None
                c.checks.catchAll = None
                if c.checks.mx is False:
                    c.status = "invalid"
                elif c.checks.mx is None:
                    c.status = "unknown"
                c.checkedAt = datetime.now(timezone.utc)
                await c.save()
                outcomes["port25_blocked_unknown"] += 1
            return {
                "port25Open": False,
                "note": "Outbound TCP port 25 is blocked on this network; recorded smtp=None honestly without pretending.",
                "outcomes": dict(outcomes),
            }

        mx_checker = MXChecker(lifetime_seconds=4.5)
        people_map = {p.id: p for p in await PersonDocument.find_all().to_list() if p.id}
        startups_map = {s.id: s for s in await StartupDocument.find_all().to_list() if s.id}
        catchall_by_domain: dict[str, bool | None] = {}
        probed_domains = 0

        for cand in cands:
            person = people_map.get(cand.personId)
            startup = startups_map.get(person.startupId) if person else None
            if startup is None:
                continue

            domain = startup.domain
            mx_res = mx_checker.check_domain(domain)
            if not mx_res.has_mx or not mx_res.mx_hosts:
                cand.status = "invalid"
                cand.checks.mx = False
                await cand.save()
                outcomes["invalid_no_mx"] += 1
                continue

            mx_host = mx_res.mx_hosts[0]
            if domain not in catchall_by_domain:
                if probed_domains >= limit_domains:
                    break
                probed_domains += 1
                random_addr = f"fn-catchall-{secrets.token_hex(6)}@{domain}"
                probe_state, _ = smtp_rcpt_probe(mx_host, random_addr)
                if probe_state == "accepted":
                    catchall_by_domain[domain] = True
                elif probe_state == "rejected":
                    catchall_by_domain[domain] = False
                else:
                    catchall_by_domain[domain] = None
                time.sleep(delay_seconds)

            is_catchall = catchall_by_domain.get(domain)
            if is_catchall is True:
                cand.checks.smtp = True
                cand.checks.catchAll = True
                cand.status = "catch_all"
                outcomes["catch_all"] += 1
            elif is_catchall is None:
                cand.checks.smtp = None
                cand.checks.catchAll = None
                cand.status = "unknown"
                outcomes["unknown"] += 1
            else:
                state, _ = smtp_rcpt_probe(mx_host, cand.address)
                cand.checks.catchAll = False
                if state == "accepted":
                    cand.checks.smtp = True
                    cand.status = "smtp_verified"
                    outcomes["smtp_verified"] += 1
                elif state == "rejected":
                    cand.checks.smtp = False
                    cand.status = "invalid"
                    outcomes["invalid"] += 1
                else:
                    cand.checks.smtp = None
                    cand.status = "unknown"
                    outcomes["unknown"] += 1
                time.sleep(delay_seconds)

            cand.checkedAt = datetime.now(timezone.utc)
            await cand.save()
    finally:
        await close_mongo_connection()

    return {"port25Open": True, "outcomes": dict(outcomes)}


def main() -> None:
    parser = argparse.ArgumentParser(description="Optional local Port-25 RCPT TO checker.")
    parser.add_argument("--limit-domains", type=int, default=20)
    parser.add_argument("--delay", type=float, default=1.5)
    args = parser.parse_args()
    result = asyncio.run(run_smtp_checks(limit_domains=args.limit_domains, delay_seconds=args.delay))
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
