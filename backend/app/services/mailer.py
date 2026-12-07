# Plain-English purpose:
# Outbound email sender (`aiosmtplib`) with mandatory approval check, daily send cap,
# CV attachment support, and hard backend `DEMO_MODE` redirection to `TEST_EMAIL`.
# Falls back cleanly to prefilled safe Gmail / `mailto:` compose links when SMTP is blocked.

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from email.message import EmailMessage
from pathlib import Path
from typing import Literal

import aiosmtplib

from app.core.config import REPO_ROOT, Settings, get_settings
from app.core.demo_mode import (
    SafeDeliveryTarget,
    build_safe_compose_links,
    enforce_demo_recipient,
)
from app.models.draft import DraftDocument


class SendGuardError(ValueError):
    """Raised when approval or daily send cap blocks sending."""


@dataclass
class MailDeliveryResult:
    """Result returned by `send_approved_draft`."""

    method: Literal["smtp", "compose_fallback"]
    target: SafeDeliveryTarget
    gmail_url: str
    mailto_url: str
    smtp_error: str | None = None


async def count_sends_today(user_id, settings: Settings | None = None) -> int:
    """Count drafts marked sent since 00:00 UTC today."""
    _ = settings
    start_of_day = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    return await DraftDocument.find(
        DraftDocument.userId == user_id,
        DraftDocument.sentAt >= start_of_day,
    ).count()


async def send_approved_draft(
    draft: DraftDocument,
    intended_email: str,
    founder_name: str,
    startup_name: str,
    resume_filename: str | None = None,
    sent_today: int = 0,
    settings: Settings | None = None,
) -> MailDeliveryResult:
    """Verify approval + cap, apply DEMO_MODE recipient redirect, and send via SMTP."""
    cfg = settings or get_settings()

    if draft.status not in {"approved", "failed"}:
        raise SendGuardError(
            "Draft must be explicitly approved before it can be sent."
        )

    if sent_today >= cfg.daily_send_cap:
        raise SendGuardError(
            f"Daily send cap reached ({sent_today}/{cfg.daily_send_cap}). Try again tomorrow."
        )

    target = enforce_demo_recipient(
        intended_email=intended_email,
        founder_name=founder_name,
        startup_name=startup_name,
        settings=cfg,
    )
    links = build_safe_compose_links(
        intended_email=intended_email,
        subject=draft.subject,
        body=draft.body,
        founder_name=founder_name,
        startup_name=startup_name,
        settings=cfg,
    )

    body_lines: list[str] = []
    if target.demo_mode and target.banner_note:
        body_lines.append(target.banner_note)
        body_lines.append("-" * 64)
    body_lines.append(draft.body)
    if draft.resumeAttached and resume_filename:
        body_lines.append("")
        body_lines.append(f"[Attached CV Reference: {resume_filename}]")

    msg = EmailMessage()
    msg["From"] = cfg.smtp_from
    msg["To"] = target.actual_to
    msg["Subject"] = (
        f"[DEMO -> {startup_name}] {draft.subject}"
        if target.demo_mode
        else draft.subject
    )
    if target.demo_mode:
        msg["X-FirstNote-Demo-Mode"] = "true"
        msg["X-FirstNote-Intended-Founder"] = f"{founder_name} <{target.original_intended_to}>"
    msg.set_content("\n".join(body_lines))

    # Attach real file from gitignored /samples/ if resumeAttached and file exists locally
    if draft.resumeAttached and resume_filename:
        safe_name = Path(resume_filename).name
        sample_path = REPO_ROOT / "samples" / safe_name
        if sample_path.is_file():
            raw_bytes = sample_path.read_bytes()
            subtype = "pdf" if safe_name.lower().endswith(".pdf") else "vnd.openxmlformats-officedocument.wordprocessingml.document"
            msg.add_attachment(
                raw_bytes,
                maintype="application",
                subtype=subtype,
                filename=safe_name,
            )

    try:
        await aiosmtplib.send(
            msg,
            hostname=cfg.smtp_host,
            port=cfg.smtp_port,
            username=cfg.smtp_user or None,
            password=cfg.smtp_password or None,
            start_tls=cfg.smtp_starttls,
            timeout=5.0,
        )
        return MailDeliveryResult(
            method="smtp",
            target=target,
            gmail_url=links["gmailUrl"],
            mailto_url=links["mailtoUrl"],
            smtp_error=None,
        )
    except Exception as exc:  # noqa: BLE001
        return MailDeliveryResult(
            method="compose_fallback",
            target=target,
            gmail_url=links["gmailUrl"],
            mailto_url=links["mailtoUrl"],
            smtp_error=str(exc),
        )

