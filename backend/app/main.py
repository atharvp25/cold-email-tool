# Plain-English purpose:
# FastAPI application entrypoint. Configures CORS, manages async MongoDB connection
# lifecycle, registers `/api/*` routers, and serves the built React SPA (`index.html`
# + static assets) for single-container Render deployment.

from __future__ import annotations

from collections.abc import AsyncIterator
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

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


def mount_frontend_spa(application: FastAPI, dist_dir: Path | None) -> None:
    """Serve built frontend static files and fallback unknown non-API paths to `index.html`."""
    if dist_dir is None or not (dist_dir / "index.html").is_file():
        return

    resolved_dist = dist_dir.resolve()
    assets_dir = resolved_dist / "assets"
    if assets_dir.is_dir():
        application.mount(
            "/assets",
            StaticFiles(directory=str(assets_dir)),
            name="frontend-assets",
        )

    index_file = resolved_dist / "index.html"

    @application.get("/{full_path:path}", include_in_schema=False)
    async def serve_spa(full_path: str) -> FileResponse:
        if full_path == "api" or full_path.startswith("api/"):
            raise HTTPException(status_code=404, detail="API route not found.")

        if full_path:
            candidate = (resolved_dist / full_path).resolve()
            if candidate.is_relative_to(resolved_dist) and candidate.is_file():
                return FileResponse(candidate)

        return FileResponse(index_file)


def create_app(frontend_dist_override: Path | None = None) -> FastAPI:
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

    dist_dir = (
        frontend_dist_override
        if frontend_dist_override is not None
        else settings.resolved_frontend_dist_dir
    )
    mount_frontend_spa(application, dist_dir)
    return application


app = create_app()
