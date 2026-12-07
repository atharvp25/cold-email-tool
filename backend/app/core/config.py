# Plain-English purpose:
# Loads environment variables from the repository .env file (or OS env), provides safe
# defaults so the app works with zero API keys, and resolves MongoDB/LLM/SMTP settings.

from __future__ import annotations

import os
from functools import lru_cache
from pathlib import Path
from typing import Literal
from urllib.parse import urlparse

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

REPO_ROOT = Path(__file__).resolve().parents[3]
ENV_FILE_PATH = REPO_ROOT / ".env"


def _load_spaced_dotenv(path: Path) -> None:
    """Support `KEY = VALUE` lines with spaces around `=` without overwriting OS env."""
    if not path.exists():
        return
    for raw_line in path.read_text(encoding="utf-8", errors="ignore").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key_part, val_part = line.split("=", 1)
        key = key_part.strip()
        val = val_part.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = val


_load_spaced_dotenv(ENV_FILE_PATH)


class Settings(BaseSettings):
    """Typed runtime configuration for FirstNote."""

    model_config = SettingsConfigDict(
        extra="ignore",
        case_sensitive=False,
    )

    app_name: str = "FirstNote"
    environment: str = "development"

    # Safety & single-user access
    demo_mode: bool = Field(default=True, alias="DEMO_MODE")
    test_email: str = Field(default="demo-student@localhost.test", alias="TEST_EMAIL")
    app_password: str = Field(default="firstnote-demo", alias="APP_PASSWORD")
    secret_key: str = Field(
        default="firstnote-local-dev-secret-key", alias="SECRET_KEY"
    )
    daily_send_cap: int = Field(default=20, alias="DAILY_SEND_CAP")

    # MongoDB
    mongodb_url: str = Field(
        default="mongodb://localhost:27017/firstnote", alias="MONGODB_URL"
    )
    mongodb_db_name: str = Field(default="firstnote", alias="MONGODB_DB_NAME")

    # LLM configuration
    llm_provider: Literal["auto", "openai_compat", "ollama", "template"] = Field(
        default="auto", alias="LLM_PROVIDER"
    )
    llm_api_key: str = Field(default="", alias="LLM_API_KEY")
    llm_base_url: str = Field(default="", alias="LLM_BASE_URL")
    llm_model: str = Field(default="", alias="LLM_MODEL")
    ollama_base_url: str = Field(
        default="http://localhost:11434", alias="OLLAMA_BASE_URL"
    )
    ollama_model: str = Field(default="llama3.2:3b", alias="OLLAMA_MODEL")

    # Outbound SMTP (Mailpit locally)
    smtp_host: str = Field(default="localhost", alias="SMTP_HOST")
    smtp_port: int = Field(default=1025, alias="SMTP_PORT")
    smtp_user: str = Field(default="", alias="SMTP_USER")
    smtp_password: str = Field(default="", alias="SMTP_PASSWORD")
    smtp_starttls: bool = Field(default=False, alias="SMTP_STARTTLS")
    smtp_from: str = Field(default="student@firstnote.local", alias="SMTP_FROM")

    # CORS & paths
    cors_origins: str = Field(
        default="http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000",
        alias="CORS_ORIGINS",
    )
    data_csv_path: str = Field(
        default=str(REPO_ROOT / "data" / "startups.csv"), alias="DATA_CSV_PATH"
    )
    reports_dir: str = Field(
        default=str(REPO_ROOT / "reports"), alias="REPORTS_DIR"
    )
    frontend_dist_dir: str = Field(default="", alias="FRONTEND_DIST_DIR")

    @property
    def resolved_frontend_dist_dir(self) -> Path | None:
        """Locate built frontend `dist` directory (container `/app/static` or local `frontend/dist`)."""
        candidates: list[Path] = []
        if self.frontend_dist_dir.strip():
            candidates.append(Path(self.frontend_dist_dir.strip()))
        candidates.append(Path(__file__).resolve().parents[2] / "static")
        candidates.append(REPO_ROOT / "frontend" / "dist")
        for cand in candidates:
            if (cand / "index.html").is_file():
                return cand.resolve()
        return None

    @property
    def resolved_db_name(self) -> str:
        """Extract DB name from MONGODB_URL path when present, else use MONGODB_DB_NAME."""
        parsed = urlparse(self.mongodb_url.strip())
        path_db = parsed.path.lstrip("/").split("/")[0].strip()
        if path_db:
            return path_db
        return self.mongodb_db_name.strip() or "firstnote"

    @property
    def cors_origin_list(self) -> list[str]:
        """Return clean list of allowed frontend origins."""
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]

    @property
    def resolved_llm_provider(self) -> Literal["openai_compat", "ollama", "template"]:
        """Choose the active LLM provider safely even when zero keys are configured."""
        if self.llm_provider == "template":
            return "template"
        if self.llm_provider == "ollama":
            return "ollama"
        if self.llm_provider == "openai_compat":
            return "openai_compat" if self.llm_api_key.strip() else "template"
        # "auto" mode:
        if self.llm_api_key.strip():
            return "openai_compat"
        return "template"

    @property
    def resolved_llm_base_url(self) -> str:
        """Resolve OpenAI-compatible base URL, auto-detecting Groq `gsk_` keys."""
        if self.llm_base_url.strip():
            return self.llm_base_url.strip().rstrip("/")
        if self.llm_api_key.strip().startswith("gsk_"):
            return "https://api.groq.com/openai/v1"
        return "https://api.openai.com/v1"

    @property
    def resolved_llm_model(self) -> str:
        """Resolve model identifier with sensible free-tier defaults."""
        if self.llm_model.strip():
            return self.llm_model.strip()
        if self.llm_api_key.strip().startswith("gsk_"):
            return "openai/gpt-oss-120b"
        return "gpt-4o-mini"


@lru_cache
def get_settings() -> Settings:
    """Return cached application settings."""
    return Settings()
