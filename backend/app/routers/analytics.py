# Plain-English purpose:
# Thin FastAPI router for Phase 6 analytics-lite (`GET /api/analytics`):
# returns sent count, replied count, reply rate %, stage funnel, and best connection hook.

from __future__ import annotations

from fastapi import APIRouter

from app.routers.tracker import build_tracker_items
from app.schemas.tracker import AnalyticsSummaryResponse
from app.services.analytics import compute_analytics_summary

router = APIRouter(prefix="/api/analytics", tags=["analytics"])


@router.get("", response_model=AnalyticsSummaryResponse)
async def get_analytics_summary() -> AnalyticsSummaryResponse:
    """Return compact outreach funnel and connection-performance analytics."""
    items = await build_tracker_items()
    return compute_analytics_summary(items)

