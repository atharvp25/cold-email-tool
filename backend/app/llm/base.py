# Plain-English purpose:
# Single unified entry point `llm.generate(prompt, schema)` used everywhere in FirstNote.
# Selects OpenAI-compatible (e.g. Groq), local Ollama, or deterministic template fallback
# based on env, and falls back gracefully on network/rate-limit/validation errors.

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass
from typing import Literal, TypeVar

from pydantic import BaseModel

from app.core.config import Settings, get_settings
from app.llm.ollama import generate_ollama
from app.llm.openai_compat import generate_openai_compat
from app.llm.template_fallback import generate_with_template

SchemaT = TypeVar("SchemaT", bound=BaseModel)


@dataclass
class LLMGenerationMeta:
    """Metadata describing which provider produced the final validated output."""

    provider_used: Literal["openai_compat", "ollama", "template_fallback"]
    fell_back: bool = False
    error_note: str | None = None


class UnifiedLLMClient:
    """Single interface `llm.generate(prompt, schema)` across all providers."""

    def __init__(self, settings: Settings | None = None) -> None:
        self._settings = settings

    @property
    def settings(self) -> Settings:
        return self._settings or get_settings()

    async def generate_with_meta(
        self,
        prompt: str,
        schema: type[SchemaT],
        fallback_builder: Callable[[], SchemaT | dict] | None = None,
        system_prompt: str = "Return ONLY valid JSON matching the requested schema.",
    ) -> tuple[SchemaT, LLMGenerationMeta]:
        """Generate structured output and report which provider fulfilled the call."""
        cfg = self.settings
        chosen = cfg.resolved_llm_provider

        if chosen == "openai_compat":
            try:
                out = await generate_openai_compat(prompt, schema, cfg, system_prompt)
                return out, LLMGenerationMeta(provider_used="openai_compat")
            except Exception as exc:  # noqa: BLE001
                if fallback_builder is None:
                    raise
                fb = generate_with_template(schema, fallback_builder)
                return fb, LLMGenerationMeta(
                    provider_used="template_fallback",
                    fell_back=True,
                    error_note=str(exc),
                )

        if chosen == "ollama":
            try:
                out = await generate_ollama(prompt, schema, cfg, system_prompt)
                return out, LLMGenerationMeta(provider_used="ollama")
            except Exception as exc:  # noqa: BLE001
                if fallback_builder is None:
                    raise
                fb = generate_with_template(schema, fallback_builder)
                return fb, LLMGenerationMeta(
                    provider_used="template_fallback",
                    fell_back=True,
                    error_note=str(exc),
                )

        fb = generate_with_template(schema, fallback_builder)
        return fb, LLMGenerationMeta(provider_used="template_fallback", fell_back=False)

    async def generate(
        self,
        prompt: str,
        schema: type[SchemaT],
        fallback_builder: Callable[[], SchemaT | dict] | None = None,
        system_prompt: str = "Return ONLY valid JSON matching the requested schema.",
    ) -> SchemaT:
        """Primary `llm.generate(prompt, schema)` interface required by specification."""
        out, _ = await self.generate_with_meta(
            prompt=prompt,
            schema=schema,
            fallback_builder=fallback_builder,
            system_prompt=system_prompt,
        )
        return out


llm = UnifiedLLMClient()

