# Plain-English purpose:
# Central registry of MongoDB collection indexes so both FastAPI startup and CLI
# scripts can inspect or verify index coverage across all 8 collections.

from __future__ import annotations

from typing import Any

from motor.motor_asyncio import AsyncIOMotorDatabase

from app.models import ALL_DOCUMENT_MODELS


async def list_collection_indexes(db: AsyncIOMotorDatabase) -> dict[str, list[str]]:
    """Return existing index names keyed by collection name."""
    summary: dict[str, list[str]] = {}
    for doc_cls in ALL_DOCUMENT_MODELS:
        coll_name = doc_cls.Settings.name
        info: dict[str, Any] = await db[coll_name].index_information()
        summary[coll_name] = sorted(info.keys())
    return summary

