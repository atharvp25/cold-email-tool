# Plain-English purpose:
# OpenAI-compatible LLM adapter (works with Groq free tier, OpenRouter, Together, etc.).
# Retries HTTP 429 rate-limit responses with exponential backoff before raising for fallback.

from __future__ import annotations

import asyncio
import json
import re
from typing import TypeVar

import httpx
from pydantic import BaseModel

from app.core.config import Settings

SchemaT = TypeVar("SchemaT", bound=BaseModel)


def extract_json_object(raw_text: str) -> dict:
    """Extract a JSON object from model text, stripping optional markdown fences."""
    cleaned = raw_text.strip()
    fence_match = re.search(r"```(?:json)?\s*(\{.*\})\s*```", cleaned, flags=re.DOTALL)
    if fence_match:
        cleaned = fence_match.group(1)
    else:
        brace_start = cleaned.find("{")
        brace_end = cleaned.rfind("}")
        if brace_start != -1 and brace_end != -1 and brace_end > brace_start:
            cleaned = cleaned[brace_start : brace_end + 1]
    return json.loads(cleaned)


async def generate_openai_compat(
    prompt: str,
    schema: type[SchemaT],
    settings: Settings,
    system_prompt: str = "Return ONLY valid JSON matching the requested schema.",
) -> SchemaT:
    """Call an OpenAI-compatible `/chat/completions` endpoint with 429 retry."""
    url = f"{settings.resolved_llm_base_url}/chat/completions"
    headers = {
        "Authorization": f"Bearer {settings.llm_api_key.strip()}",
        "Content-Type": "application/json",
    }
    schema_json = json.dumps(schema.model_json_schema(), ensure_ascii=True)
    payload = {
        "model": settings.resolved_llm_model,
        "temperature": 0.2,
        "response_format": {"type": "json_object"},
        "messages": [
            {
                "role": "system",
                "content": f"{system_prompt}\nJSON Schema:\n{schema_json}",
            },
            {"role": "user", "content": prompt},
        ],
    }

    delays = [1.0, 2.5]
    last_exc: Exception | None = None
    async with httpx.AsyncClient(timeout=25.0) as client:
        for attempt in range(len(delays) + 1):
            try:
                resp = await client.post(url, headers=headers, json=payload)
                if resp.status_code == 429 and attempt < len(delays):
                    await asyncio.sleep(delays[attempt])
                    continue
                resp.raise_for_status()
                data = resp.json()
                content = data["choices"][0]["message"]["content"]
                parsed = extract_json_object(content)
                return schema.model_validate(parsed)
            except Exception as exc:  # noqa: BLE001
                last_exc = exc
                if attempt < len(delays) and isinstance(exc, httpx.HTTPStatusError) and exc.response.status_code == 429:
                    await asyncio.sleep(delays[attempt])
                    continue
                break

    raise RuntimeError(f"OpenAI-compatible LLM call failed: {last_exc}") from last_exc

