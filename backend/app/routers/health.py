# Plain-English purpose:
# Health check router (`GET /api/health`) reporting MongoDB status, index coverage,
# active LLM provider fallback state, seeded counts, and DEMO_MODE redirect safety.

from __future__ import annotations

from fastapi import APIRouter, Depends

from app.core.config import Settings, get_settings
from app.db.indexes import list_collection_indexes
from app.db.mongo import get_database, ping_mongo
from app.models import PersonDocument, StartupDocument
from app.schemas.common import HealthResponse

router = APIRouter(prefix="/api", tags=["health"])


@router.get("/health", response_model=HealthResponse)
async def health_check(settings: Settings = Depends(get_settings)) -> HealthResponse:
    """Return live connectivity, database counts, and safety-guard status."""
    connected, detail = await ping_mongo()
    db = get_database()
    indexes: dict[str, list[str]] = {}
    startup_count = 0
    founder_count = 0

    if connected and db is not None:
        indexes = await list_collection_indexes(db)
        startup_count = await StartupDocument.count()
        founder_count = await PersonDocument.count()

    active_provider = settings.resolved_llm_provider
    active_model = (
        settings.resolved_llm_model
        if active_provider == "openai_compat"
        else settings.ollama_model
        if active_provider == "ollama"
        else "deterministic-template"
    )

    return HealthResponse(
        status="ok" if connected else "degraded",
        appName=settings.app_name,
        mongoConnected=connected,
        mongoDetail=detail,
        databaseName=settings.resolved_db_name,
        demoMode=settings.demo_mode,
        testEmail=settings.test_email,
        llmProvider=active_provider,
        llmModel=active_model,
        dailySendCap=settings.daily_send_cap,
        startupCount=startup_count,
        founderCount=founder_count,
        indexes=indexes,
    )

