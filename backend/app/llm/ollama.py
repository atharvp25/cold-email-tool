# Plain-English purpose:
# Local Ollama LLM adapter (`/api/chat`) so students can run local open models
# without any cloud API key.

from __future__ import annotations

import json
from typing import TypeVar

import httpx
from pydantic import BaseModel

from app.core.config import Settings
from app.llm.openai_compat import extract_json_object

SchemaT = TypeVar("SchemaT", bound=BaseModel)


async def generate_ollama(
    prompt: str,
    schema: type[SchemaT],
    settings: Settings,
    system_prompt: str = "Return ONLY valid JSON matching the requested schema.",
) -> SchemaT:
    """Call local Ollama `/api/chat` in JSON mode and validate with Pydantic."""
    url = f"{settings.ollama_base_url.rstrip('/')}/api/chat"
    schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=True)
    payload = {
        "model": settings.ollama_model,
        "stream": False,
        "format": "json",
        "messages": [
            {"role": "system", "content": f"{system_prompt}\nJSON Schema:\n{schema_json}"},
            {"role": "user", "content": prompt},
        ],
    }
    async with httpx.AsyncClient(timeout=35.0) as client:
        resp = await client.post(url, json=payload)
        resp.raise_for_status()
        data = resp.json()
        content = data.get("message", {}).get("content", "")
        parsed = extract_json_object(content)
        return schema.model_validate(parsed)

