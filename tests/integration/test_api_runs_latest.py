"""Integration tests for latest import and scan run endpoints (D-17, INFR-06)."""

from __future__ import annotations

import shutil
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import delete

import spcs.api.deps as deps
from spcs.api.main import app
from spcs.db.session import SessionLocal
from spcs.models.import_errors import ImportError
from spcs.models.import_runs import ImportRun
from spcs.models.scan_orphans import ScanOrphan
from spcs.models.scan_runs import ScanRun
from spcs.models.students_staging import StudentsStaging

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "Student"
VALID_CSV = Path(__file__).resolve().parent.parent / "fixtures" / "csv" / "valid.csv"

client = TestClient(app)

_POLL_INTERVAL_SEC = 0.25
_POLL_TIMEOUT_SEC = 30


def _setup_templates(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> Path:
    """Point TEMPLATES_ROOT at tmp_path and copy valid.csv for import POST."""
    templates = tmp_path / "templates"
    templates.mkdir()
    shutil.copy(VALID_CSV, templates / "valid.csv")
    monkeypatch.setattr(deps, "TEMPLATES_ROOT", templates)
    return templates


def _poll_import_run(run_id: int) -> dict:
    """Poll import run until status leaves running (see test_api_operations.py)."""
    deadline = time.monotonic() + _POLL_TIMEOUT_SEC
    while time.monotonic() < deadline:
        response = client.get(f"/api/v1/import-runs/{run_id}")
        assert response.status_code == 200
        payload = response.json()
        if payload.get("status") not in (None, "running"):
            return payload
        time.sleep(_POLL_INTERVAL_SEC)
    raise AssertionError(f"import run {run_id} did not complete within {_POLL_TIMEOUT_SEC}s")


def _poll_scan_run(run_id: int) -> dict:
    """Poll scan run until status leaves running (see test_api_operations.py)."""
    deadline = time.monotonic() + _POLL_TIMEOUT_SEC
    while time.monotonic() < deadline:
        response = client.get(f"/api/v1/scan-runs/{run_id}")
        assert response.status_code == 200
        payload = response.json()
        if payload.get("status") not in (None, "running"):
            return payload
        time.sleep(_POLL_INTERVAL_SEC)
    raise AssertionError(f"scan run {run_id} did not complete within {_POLL_TIMEOUT_SEC}s")


def _clear_import_runs() -> None:
    """Remove all import runs so empty-table 404 tests are deterministic."""
    session = SessionLocal()
    try:
        session.execute(delete(ImportError))
        session.execute(delete(StudentsStaging))
        session.execute(delete(ImportRun))
        session.commit()
    finally:
        session.close()


def _clear_scan_runs() -> None:
    """Remove all scan runs so empty-table 404 tests are deterministic."""
    session = SessionLocal()
    try:
        session.execute(delete(ScanOrphan))
        session.execute(delete(ScanRun))
        session.commit()
    finally:
        session.close()


@pytest.mark.integration
def test_latest_import_run_404_when_empty(database_url: str | None) -> None:
    """GET /import-runs/latest returns 404 when no import runs exist (D-16)."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    _clear_import_runs()

    response = client.get("/api/v1/import-runs/latest")
    assert response.status_code == 404
    assert "No import runs recorded" in response.json()["detail"]


@pytest.mark.integration
def test_latest_scan_run_404_when_empty(database_url: str | None) -> None:
    """GET /scan-runs/latest returns 404 when no scan runs exist (D-16)."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    _clear_scan_runs()

    response = client.get("/api/v1/scan-runs/latest")
    assert response.status_code == 404
    assert "No scan runs recorded" in response.json()["detail"]


@pytest.mark.integration
def test_latest_import_run_after_post_import(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """GET /import-runs/latest returns the most recently completed import run."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    _setup_templates(tmp_path, monkeypatch)

    response = client.post("/api/v1/import", json={"path": "valid.csv"})
    assert response.status_code == 202
    run_id = response.json()["import_run_id"]

    final = _poll_import_run(run_id)
    assert final["status"] == "completed"

    latest = client.get("/api/v1/import-runs/latest")
    assert latest.status_code == 200
    body = latest.json()
    assert body["id"] == run_id
    assert body["status"] == "completed"
    assert isinstance(body["success_count"], int)
    assert isinstance(body["error_count"], int)


@pytest.mark.integration
def test_latest_scan_run_matches_most_recent(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
) -> None:
    """GET /scan-runs/latest returns the scan run with highest started_at."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    monkeypatch.setenv("DATA_ROOT", str(FIXTURES_DIR))

    response = client.post("/api/v1/scan")
    assert response.status_code == 202
    run_id = response.json()["scan_run_id"]

    final = _poll_scan_run(run_id)
    assert final["status"] == "completed"

    latest = client.get("/api/v1/scan-runs/latest")
    assert latest.status_code == 200
    body = latest.json()
    assert body["id"] == run_id
    assert isinstance(body["files_linked"], int)
    assert isinstance(body["orphans_found"], int)
    assert body["completed_at"] is not None
