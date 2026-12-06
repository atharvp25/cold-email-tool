# Plain-English purpose:
# Simple shared-password gate from APP_PASSWORD env var for single-student demo access.
# Issues and verifies an HMAC-signed token without OAuth, signup, or external auth services.

from __future__ import annotations

import hashlib
import hmac
import secrets

from fastapi import Depends, Header, HTTPException, status

from app.core.config import Settings, get_settings


def create_access_token(settings: Settings | None = None) -> str:
    """Create a deterministic HMAC token tied to the configured shared password."""
    cfg = settings or get_settings()
    msg = f"firstnote-demo-user:{cfg.app_password}".encode("utf-8")
    sig = hmac.new(cfg.secret_key.encode("utf-8"), msg, hashlib.sha256).hexdigest()
    return f"fn_{sig}"


def verify_password(candidate: str, settings: Settings | None = None) -> bool:
    """Compare candidate password in constant time against APP_PASSWORD."""
    cfg = settings or get_settings()
    return secrets.compare_digest(candidate.strip(), cfg.app_password.strip())


def verify_access_token(
    x_app_token: str | None = Header(default=None),
    authorization: str | None = Header(default=None),
    settings: Settings = Depends(get_settings),
) -> bool:
    """Validate optional Bearer or X-App-Token header when APP_PASSWORD is enabled."""
    if not settings.app_password.strip():
        return True

    token = x_app_token or ""
    if not token and authorization and authorization.lower().startswith("bearer "):
        token = authorization[7:].strip()

    expected = create_access_token(settings)
    if token and secrets.compare_digest(token, expected):
        return True

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or missing access token. Enter the shared app password.",
    )

