# Plain-English purpose:
# Hard backend safety guard ensuring NO email or prefilled mail link ever targets a
# real founder while DEMO_MODE is active. Redirects every recipient to TEST_EMAIL.

from __future__ import annotations

import re
from dataclasses import dataclass
from urllib.parse import quote

from app.core.config import Settings, get_settings

EMAIL_SYNTAX_RE = re.compile(r"^[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Za-z]{2,}$")


class DemoModeSafetyError(RuntimeError):
    """Raised when DEMO_MODE cannot safely redirect an outbound message."""


@dataclass(frozen=True)
class SafeDeliveryTarget:
    """Verified outbound recipient after applying the backend DEMO_MODE guard."""

    actual_to: str
    original_intended_to: str
    demo_mode: bool
    redirected: bool
    banner_note: str


def is_valid_email_syntax(address: str) -> bool:
    """Return True when an email string passes strict RFC-lite syntax checks."""
    return bool(address and EMAIL_SYNTAX_RE.match(address.strip()))


def enforce_demo_recipient(
    intended_email: str,
    founder_name: str = "",
    startup_name: str = "",
    settings: Settings | None = None,
) -> SafeDeliveryTarget:
    """Rewrite recipient to TEST_EMAIL whenever DEMO_MODE is True.

    Never allows falling back to `intended_email` if `TEST_EMAIL` is missing or broken.
    """
    cfg = settings or get_settings()
    clean_intended = (intended_email or "").strip()

    if cfg.demo_mode:
        safe_test_to = (cfg.test_email or "").strip()
        if not is_valid_email_syntax(safe_test_to):
            raise DemoModeSafetyError(
                "DEMO_MODE is enabled, so sending requires a valid TEST_EMAIL in .env."
            )
        target_label = " / ".join(p for p in [founder_name, startup_name] if p) or "founder"
        banner = (
            f"[DEMO MODE — Redirected to {safe_test_to}; "
            f"never sent to {target_label} ({clean_intended or 'no-address'})]"
        )
        return SafeDeliveryTarget(
            actual_to=safe_test_to,
            original_intended_to=clean_intended,
            demo_mode=True,
            redirected=True,
            banner_note=banner,
        )

    if not is_valid_email_syntax(clean_intended):
        raise DemoModeSafetyError(f"Invalid recipient email syntax: {clean_intended!r}")

    return SafeDeliveryTarget(
        actual_to=clean_intended,
        original_intended_to=clean_intended,
        demo_mode=False,
        redirected=False,
        banner_note="",
    )


def build_safe_compose_links(
    intended_email: str,
    subject: str,
    body: str,
    founder_name: str = "",
    startup_name: str = "",
    settings: Settings | None = None,
) -> dict[str, str]:
    """Build Gmail web compose and mailto URLs that STILL obey DEMO_MODE redirection."""
    target = enforce_demo_recipient(
        intended_email=intended_email,
        founder_name=founder_name,
        startup_name=startup_name,
        settings=settings,
    )
    effective_body = f"{target.banner_note}\n\n{body}" if target.demo_mode else body
    q_to = quote(target.actual_to)
    q_sub = quote(subject)
    q_body = quote(effective_body)

    return {
        "actualTo": target.actual_to,
        "gmailUrl": (
            f"https://mail.google.com/mail/?view=cm&fs=1&to={q_to}&su={q_sub}&body={q_body}"
        ),
        "mailtoUrl": f"mailto:{q_to}?subject={q_sub}&body={q_body}",
    }

