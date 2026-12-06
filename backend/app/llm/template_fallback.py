# Plain-English purpose:
# Deterministic zero-key fallback provider for `llm.generate(prompt, schema)`.
# Ensures FirstNote still runs end-to-end when no hosted LLM key or local Ollama is available.

from __future__ import annotations

from collections.abc import Callable
from typing import TypeVar

from pydantic import BaseModel

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class TemplateFallbackUnavailableError(RuntimeError):
    """Raised when no LLM key is configured and no deterministic builder was supplied."""


def generate_with_template(
    schema: type[SchemaT],
    fallback_builder: Callable[[], SchemaT | dict] | None = None,
) -> SchemaT:
    """Build and validate `schema` deterministically without calling any external model."""
    if fallback_builder is None:
        raise TemplateFallbackUnavailableError(
            f"No deterministic fallback builder provided for {schema.__name__}."
        )
    result = fallback_builder()
    if isinstance(result, schema):
        return result
    return schema.model_validate(result)

