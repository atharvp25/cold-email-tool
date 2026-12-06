# Plain-English purpose:
# Manages the async Motor MongoDB client, initializes Beanie models + indexes,
# and seeds the single demo student record on startup.

from __future__ import annotations

from beanie import init_beanie
from motor.motor_asyncio import AsyncIOMotorClient, AsyncIOMotorDatabase

from app.core.config import Settings, get_settings
from app.models import ALL_DOCUMENT_MODELS, UserDocument

_client: AsyncIOMotorClient | None = None
_database: AsyncIOMotorDatabase | None = None


async def connect_to_mongo(settings: Settings | None = None) -> AsyncIOMotorDatabase:
    """Connect to MongoDB, initialize Beanie documents/indexes, and ensure demo user."""
    global _client, _database
    cfg = settings or get_settings()
    _client = AsyncIOMotorClient(cfg.mongodb_url, serverSelectionTimeoutMS=5000)
    _database = _client[cfg.resolved_db_name]
    await init_beanie(database=_database, document_models=ALL_DOCUMENT_MODELS)
    await ensure_demo_user()
    return _database


async def close_mongo_connection() -> None:
    """Cleanly close the active Motor client."""
    global _client, _database
    if _client is not None:
        _client.close()
    _client = None
    _database = None


def get_database() -> AsyncIOMotorDatabase | None:
    """Return initialized database handle if connected."""
    return _database


async def ping_mongo() -> tuple[bool, str]:
    """Ping MongoDB and return (connected, detail)."""
    if _database is None:
        return False, "not_initialized"
    try:
        await _database.command("ping")
        return True, "ok"
    except Exception as exc:  # noqa: BLE001
        return False, str(exc)


async def ensure_demo_user() -> UserDocument:
    """Return the single demo student user, creating it once if missing."""
    existing = await UserDocument.find_one(UserDocument.email == "student@firstnote.local")
    if existing is not None:
        return existing
    user = UserDocument(
        name="Demo Student",
        email="student@firstnote.local",
    )
    await user.insert()
    return user

