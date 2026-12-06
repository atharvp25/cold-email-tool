# Plain-English purpose:
# Lightweight shared-password login and session status routes for the single demo user.

from __future__ import annotations

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, status

from app.core.config import Settings, get_settings
from app.core.security import create_access_token, verify_access_token, verify_password
from app.db.mongo import ensure_demo_user
from app.models import DraftDocument, PersonDocument, ProfileDocument, StartupDocument
from app.schemas.common import LoginRequest, LoginResponse, SessionResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
async def login(
    payload: LoginRequest,
    settings: Settings = Depends(get_settings),
) -> LoginResponse:
    """Verify shared APP_PASSWORD and return session token."""
    if not verify_password(payload.password, settings):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect app password.",
        )
    user = await ensure_demo_user()
    return LoginResponse(
        authenticated=True,
        token=create_access_token(settings),
        userName=user.name,
        userEmail=user.email,
        demoMode=settings.demo_mode,
        testEmail=settings.test_email,
        dailySendCap=settings.daily_send_cap,
    )


@router.get("/session", response_model=SessionResponse)
async def get_session(
    _: bool = Depends(verify_access_token),
    settings: Settings = Depends(get_settings),
) -> SessionResponse:
    """Return current demo user metadata, daily send usage, and dataset counts."""
    user = await ensure_demo_user()
    profile = await ProfileDocument.find_one(ProfileDocument.userId == user.id)
    start_of_day = datetime.now(timezone.utc).replace(
        hour=0, minute=0, second=0, microsecond=0
    )
    sent_today = await DraftDocument.find(
        DraftDocument.userId == user.id,
        DraftDocument.sentAt >= start_of_day,
    ).count()

    return SessionResponse(
        userName=user.name,
        userEmail=user.email,
        demoMode=settings.demo_mode,
        testEmail=settings.test_email,
        dailySendCap=settings.daily_send_cap,
        sentToday=sent_today,
        startupCount=await StartupDocument.count(),
        founderCount=await PersonDocument.count(),
        profileConfirmed=bool(profile and profile.confirmed),
    )

