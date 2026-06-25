"""Integration tests for SPA static serving via app.frontend() (INFR-06, D-19).

Verifies API route precedence over SPA fallback and index.html served at /.
"""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from spcs.api.main import app

PROJECT_ROOT = Path(__file__).resolve().parents[2]
WEB_DIST = PROJECT_ROOT / "web" / "dist"
FIXTURE_DIST = Path(__file__).resolve().parents[1] / "fixtures" / "web" / "dist"

client = TestClient(app)


@pytest.fixture(scope="module", autouse=True)
def _ensure_web_dist() -> None:
    """Copy minimal dist fixture so TestClient can serve SPA when host web/dist is absent."""
    WEB_DIST.mkdir(parents=True, exist_ok=True)
    shutil.copy(FIXTURE_DIST / "index.html", WEB_DIST / "index.html")


@pytest.mark.integration
def test_api_precedence_returns_json_not_spa_html() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert "application/json" in response.headers.get("content-type", "")


@pytest.mark.integration
def test_spa_index_served_at_root() -> None:
    response = client.get("/")
    assert response.status_code == 200
    assert "text/html" in response.headers.get("content-type", "")
    assert "SPCS" in response.text
