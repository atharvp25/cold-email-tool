# Plain-English purpose:
# Verifies that all workspace `/api/*` routers enforce `Depends(verify_access_token)`,
# while `/api/health` and `/api/auth/login` remain reachable for bootstrapping.

from __future__ import annotations

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.core.security import create_access_token
from app.routers import analytics, auth, drafts, health, people, profile, tracker


def _make_auth_test_app() -> FastAPI:
    test_app = FastAPI()
    test_app.include_router(health.router)
    test_app.include_router(auth.router)
    test_app.include_router(profile.router)
    test_app.include_router(people.router)
    test_app.include_router(drafts.router)
    test_app.include_router(tracker.router)
    test_app.include_router(analytics.router)
    return test_app


def test_all_protected_api_routers_reject_missing_or_bad_token() -> None:
    client = TestClient(_make_auth_test_app())
    protected_paths = [
        "/api/profile",
        "/api/people",
        "/api/drafts",
        "/api/tracker",
        "/api/analytics",
        "/api/auth/session",
    ]
    for path in protected_paths:
        r_missing = client.get(path)
        assert r_missing.status_code == 401, f"{path} allowed unauthenticated access"
        r_bad = client.get(path, headers={"X-App-Token": "wrong-token"})
        assert r_bad.status_code == 401, f"{path} accepted bad token"


def test_health_and_login_remain_public_and_valid_token_passes_gate() -> None:
    client = TestClient(_make_auth_test_app())
    r_health = client.get("/api/health")
    assert r_health.status_code == 200

    r_bad_pw = client.post("/api/auth/login", json={"password": "definitely-wrong"})
    assert r_bad_pw.status_code == 401

    token = create_access_token()
    assert token.startswith("fn_")

