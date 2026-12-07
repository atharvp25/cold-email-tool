# Plain-English purpose:
# Pure deterministic helpers for Phase 6 pipeline stage normalization and analytics-lite
# computation (sent count, replied count, reply rate %, due reminders, and best-performing
# shared connection type).

from __future__ import annotations

from collections import defaultdict
from datetime import datetime, timezone

from app.schemas.tracker import (
    TRACKER_STAGES_ORDER,
    AnalyticsSummaryResponse,
    ConnectionPerformanceItem,
    TrackerCardItem,
    TrackerStage,
)

SENT_OR_LATER_STAGES: set[TrackerStage] = {
    "sent",
    "replied",
    "call_booked",
    "chat_done",
}

REPLIED_OR_LATER_STAGES: set[TrackerStage] = {
    "replied",
    "call_booked",
    "chat_done",
}

CALL_OR_DONE_STAGES: set[TrackerStage] = {
    "call_booked",
    "chat_done",
}


def normalize_stage(raw_person_stage: str | None, draft_status: str | None) -> TrackerStage:
    """Resolve canonical 9-stage pipeline bucket from person stage and draft status."""
    mapping: dict[str, TrackerStage] = {
        "new": "new",
        "draft": "drafted",
        "drafted": "drafted",
        "approved": "approved",
        "sent": "sent",
        "failed": "approved",
        "replied": "replied",
        "call_booked": "call_booked",
        "chat_done": "chat_done",
        "not_interested": "not_interested",
        "archived": "archived",
    }
    if raw_person_stage and raw_person_stage.lower() in mapping:
        return mapping[raw_person_stage.lower()]
    if draft_status and draft_status.lower() in mapping:
        return mapping[draft_status.lower()]
    return "new"


def normalize_connection_bucket(shared_connection: str) -> str:
    """Group free-text shared connection label into clean analytics buckets."""
    raw = (shared_connection or "").strip()
    if not raw:
        return "Unclassified"
    low = raw.lower()
    if "alma mater" in low or "college" in low:
        return "Shared College"
    if low.startswith("ex-") or "past company" in low:
        return "Shared Past Company"
    if low.startswith("hometown"):
        return "Hometown Match"
    if low.startswith("hub") or "city" in low:
        return "Same City"
    if low.startswith("sector"):
        return "Sector Fit"
    if low.startswith("stack"):
        return "Tech Stack Fit"
    return raw.split("·")[0].strip()


def compute_analytics_summary(
    items: list[TrackerCardItem],
    now: datetime | None = None,
) -> AnalyticsSummaryResponse:
    """Compute sent/replied metrics, reply rate %, stage counts, and best connection type."""
    ref_now = now or datetime.now(timezone.utc)
    stage_counts: dict[str, int] = {st: 0 for st in TRACKER_STAGES_ORDER}
    conn_sent: dict[str, int] = defaultdict(int)
    conn_replied: dict[str, int] = defaultdict(int)
    due_reminders = 0

    for item in items:
        stage_counts[item.stage] = stage_counts.get(item.stage, 0) + 1
        if item.nextReminderAt is not None:
            rem = item.nextReminderAt
            if rem.tzinfo is None:
                rem = rem.replace(tzinfo=timezone.utc)
            if rem <= ref_now:
                due_reminders += 1

        if item.stage in SENT_OR_LATER_STAGES:
            bucket = normalize_connection_bucket(item.sharedConnection)
            conn_sent[bucket] += 1
            if item.stage in REPLIED_OR_LATER_STAGES:
                conn_replied[bucket] += 1

    sent_count = sum(stage_counts[s] for s in SENT_OR_LATER_STAGES)
    replied_count = sum(stage_counts[s] for s in REPLIED_OR_LATER_STAGES)
    call_booked_count = sum(stage_counts[s] for s in CALL_OR_DONE_STAGES)
    reply_rate = round((replied_count / sent_count) * 100.0, 1) if sent_count > 0 else 0.0

    perf: list[ConnectionPerformanceItem] = []
    for bucket, s_cnt in conn_sent.items():
        r_cnt = conn_replied.get(bucket, 0)
        perf.append(
            ConnectionPerformanceItem(
                connectionType=bucket,
                sent=s_cnt,
                replied=r_cnt,
                replyRatePct=round((r_cnt / s_cnt) * 100.0, 1) if s_cnt > 0 else 0.0,
            )
        )
    perf.sort(key=lambda x: (-x.replyRatePct, -x.replied, -x.sent, x.connectionType))

    best_conn: str | None = None
    if perf and any(p.replied > 0 for p in perf):
        best_conn = perf[0].connectionType
    elif perf:
        best_conn = perf[0].connectionType

    return AnalyticsSummaryResponse(
        totalTracked=len(items),
        draftedCount=stage_counts["drafted"],
        approvedCount=stage_counts["approved"],
        sentCount=sent_count,
        repliedCount=replied_count,
        callBookedCount=call_booked_count,
        replyRatePct=reply_rate,
        dueRemindersCount=due_reminders,
        bestConnectionType=best_conn,
        stageCounts=stage_counts,
        connectionPerformance=perf,
    )

