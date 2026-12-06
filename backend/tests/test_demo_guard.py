# Plain-English purpose:
# Verifies the hard DEMO_MODE backend safety rule: a real founder email address must
# NEVER receive mail or appear as `to=` in compose links when DEMO_MODE=true.

from __future__ import annotations

import pytest

from app.core.config import Settings
from app.core.demo_mode import (
    DemoModeSafetyError,
    build_safe_compose_links,
    enforce_demo_recipient,
)


def _make_settings(*, demo_mode: bool = True, test_email: str = "safe-inbox@example.org") -> Settings:
    return Settings(
        DEMO_MODE=demo_mode,
        TEST_EMAIL=test_email,
        MONGODB_URL="mongodb://localhost:27017/firstnote_test",
    )


def test_demo_mode_always_redirects_real_founder_email() -> None:
    settings = _make_settings(demo_mode=True, test_email="student.test@example.org")
    real_founder = "prajwal@clueso.io"

    target = enforce_demo_recipient(
        intended_email=real_founder,
        founder_name="Prajwal Prakash",
        startup_name="Clueso",
        settings=settings,
    )

    assert target.actual_to == "student.test@example.org"
    assert target.actual_to != real_founder
    assert target.demo_mode is True
    assert target.redirected is True
    assert "DEMO MODE" in target.banner_note


def test_demo_mode_refuses_send_when_test_email_missing_or_invalid() -> None:
    broken_settings = _make_settings(demo_mode=True, test_email="")

    with pytest.raises(DemoModeSafetyError):
        enforce_demo_recipient(
            intended_email="founder@realstartup.in",
            settings=broken_settings,
        )


def test_compose_links_also_redirect_to_test_email_in_demo_mode() -> None:
    settings = _make_settings(demo_mode=True, test_email="mytest@inbox.dev")
    real_founder = "akash@clueso.io"

    links = build_safe_compose_links(
        intended_email=real_founder,
        subject="Quick question on Clueso",
        body="Hi Akash, loved reading about your engineering work.",
        founder_name="Akash Anand",
        startup_name="Clueso",
        settings=settings,
    )

    assert links["actualTo"] == "mytest@inbox.dev"
    assert "to=mytest%40inbox.dev" in links["gmailUrl"]
    assert links["mailtoUrl"].startswith("mailto:mytest%40inbox.dev?")
    assert "to=akash" not in links["gmailUrl"]
    assert not links["mailtoUrl"].startswith("mailto:akash")

