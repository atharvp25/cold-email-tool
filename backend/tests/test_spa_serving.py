# Plain-English purpose:
# Verifies single-container SPA serving in FastAPI: `/`, `/people`, and static `/assets/*`
# serve the built frontend while `/api/health` returns JSON and unknown `/api/*` returns 404 JSON.

from __future__ import annotations

from pathlib import Path

from fastapi import FastAPI
from fastapi.testclient import TestClient

from app.main import mount_frontend_spa
from app.routers import health


def test_spa_serves_index_assets_and_preserves_api_routes(tmp_path: Path) -> None:
    (tmp_path / "index.html").write_text(
        "<!doctype html><html><body><div id='root'>FirstNote</div></body></html>",
        encoding="utf-8",
    )
    assets_dir = tmp_path / "assets"
    assets_dir.mkdir()
    (assets_dir / "app.js").write_text("console.log('ok');", encoding="utf-8")

    test_app = FastAPI()
    test_app.include_router(health.router)
    mount_frontend_spa(test_app, tmp_path)

    client = TestClient(test_app)

    r_root = client.get("/")
    assert r_root.status_code == 200
    assert "text/html" in r_root.headers["content-type"]
    assert "FirstNote" in r_root.text

    r_spa = client.get("/people")
    assert r_spa.status_code == 200
    assert "FirstNote" in r_spa.text

    r_asset = client.get("/assets/app.js")
    assert r_asset.status_code == 200
    assert "console.log('ok')" in r_asset.text

    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert "appName" in r_health.json()

    r_api_404 = client.get("/api/does-not-exist")
    assert r_api_404.status_code == 404
    assert r_api_404.json()["detail"] == "API route not found."

