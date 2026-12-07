# Plain-English purpose:
# FastAPI application entrypoint. Configures CORS, manages async MongoDB connection
# lifecycle, and registers thin API routers.

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.core.config import get_settings
from app.db.mongo import close_mongo_connection, connect_to_mongo
from app.routers import analytics, auth, drafts, health, people, profile, tracker


@asynccontextmanager
async def lifespan(_: FastAPI) -> AsyncIterator[None]:
    """Initialize Beanie + MongoDB indexes on startup and close cleanly on shutdown."""
    settings = get_settings()
    await connect_to_mongo(settings)
    try:
        yield
    finally:
        await close_mongo_connection()


def create_app() -> FastAPI:
    """Construct and configure the FastAPI application."""
    settings = get_settings()
    application = FastAPI(
        title="FirstNote API",
        description="Thoughtful cold outreach to Indian startup founders, grounded in verified facts.",
        version="0.1.0",
        lifespan=lifespan,
    )

    application.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    application.include_router(health.router)
    application.include_router(auth.router)
    application.include_router(profile.router)
    application.include_router(people.router)
    application.include_router(drafts.router)
    application.include_router(tracker.router)
    application.include_router(analytics.router)
    return application


app = create_app()

