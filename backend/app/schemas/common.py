# Plain-English purpose:
# Pydantic request/response schemas for `/api/health` and `/api/auth/*` endpoints.

from __future__ import annotations

from pydantic import BaseModel, Field


class HealthResponse(BaseModel):
    """System readiness payload returned by `GET /api/health`."""

    status: str
    appName: str
    mongoConnected: bool
    mongoDetail: str
    databaseName: str
    demoMode: bool
    testEmail: str
    llmProvider: str
    llmModel: str
    dailySendCap: int
    startupCount: int = 0
    founderCount: int = 0
    indexes: dict[str, list[str]] = Field(default_factory=dict)


class LoginRequest(BaseModel):
    """Password payload posted to `POST /api/auth/login`."""

    password: str


class LoginResponse(BaseModel):
    """Access token and demo user session metadata."""

    authenticated: bool
    token: str
    userName: str
    userEmail: str
    demoMode: bool
    testEmail: str
    dailySendCap: int


class SessionResponse(BaseModel):
    """Current single-user session state returned by `GET /api/auth/session`."""

    userName: str
    userEmail: str
    demoMode: bool
    testEmail: str
    dailySendCap: int
    sentToday: int
    startupCount: int
    founderCount: int
    profileConfirmed: bool

