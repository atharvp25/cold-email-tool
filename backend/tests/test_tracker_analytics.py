# Plain-English purpose:
# Unit tests for Phase 6 tracker stage normalization, reply-rate calculation,
# overdue follow-up counting, and best-performing connection-type analytics.

from __future__ import annotations

from datetime import datetime, timedelta, timezone

from app.schemas.tracker import TrackerCardItem
from app.services.analytics import (
    compute_analytics_summary,
    normalize_connection_bucket,
    normalize_stage,
)


def _card(
    person_id: str,
    stage: str,
    conn: str,
    reminder_offset_days: int | None = None,
) -> TrackerCardItem:
    now = datetime.now(timezone.utc)
    rem = now + timedelta(days=reminder_offset_days) if reminder_offset_days is not None else None
    return TrackerCardItem(
        personId=person_id,
        founderName=f"Founder {person_id}",
        founderRole="Co-Founder",
        startupName=f"Startup {person_id}",
        startupDomain=f"s{person_id}.in",
        startupCity="Bengaluru",
        stage=stage,  # type: ignore[arg-type]
        sharedConnection=conn,
        nextReminderAt=rem,
        reminderOverdue=bool(reminder_offset_days is not None and reminder_offset_days < 0),
        updatedAt=now,
    )


def test_stage_normalization_and_connection_buckets() -> None:
    assert normalize_stage(None, "draft") == "drafted"
    assert normalize_stage("call_booked", "sent") == "call_booked"
    assert normalize_connection_bucket("Shared alma mater · IIT Delhi") == "Shared College"
    assert normalize_connection_bucket("Ex-Swiggy") == "Shared Past Company"
    assert normalize_connection_bucket("Sector · AI") == "Sector Fit"


def test_analytics_computes_reply_rate_and_best_connection_type() -> None:
    items = [
        _card("1", "sent", "Sector · AI", reminder_offset_days=-2),
        _card("2", "sent", "Sector · AI"),
        _card("3", "replied", "Shared alma mater · IIT Delhi"),
        _card("4", "call_booked", "Shared alma mater · IIT Bombay"),
        _card("5", "drafted", "Hub · Bengaluru"),
    ]
    summary = compute_analytics_summary(items)

    assert summary.totalTracked == 5
    assert summary.sentCount == 4
    assert summary.repliedCount == 2
    assert summary.callBookedCount == 1
    assert summary.replyRatePct == 50.0
    assert summary.dueRemindersCount == 1
    assert summary.bestConnectionType == "Shared College"

