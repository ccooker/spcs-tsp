"""Integration tests for API-03 import, scan, workflow triggers and polling."""

from __future__ import annotations

import shutil
import time
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

import spcs.api.deps as deps
from spcs.api.main import app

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
    """Poll import run until status leaves running."""
    deadline = time.monotonic() + _POLL_TIMEOUT_SEC
    while time.monotonic() < deadline:
        response = client.get(f"/api/v1/import-runs/{run_id}")
        assert response.status_code == 200
        payload = response.json()
        if payload.get("status") not in (None, "running"):
            return payload
        time.sleep(_POLL_INTERVAL_SEC)
    raise AssertionError(f"import run {run_id} did not complete within {_POLL_TIMEOUT_SEC}s")


def _reset_stuck_running_scans() -> None:
    """Clear orphaned scan_runs rows stuck in running from prior test runs."""
    from datetime import UTC, datetime

    from sqlalchemy import select

    from spcs.db.session import SessionLocal
    from spcs.models.scan_runs import ScanRun

    session = SessionLocal()
    try:
        runs = session.scalars(select(ScanRun).where(ScanRun.status == "running")).all()
        if not runs:
            return
        now = datetime.now(UTC)
        for run in runs:
            run.status = "failed"
            run.completed_at = now
        session.commit()
    finally:
        session.close()


@pytest.mark.integration
def test_import_returns_202_and_completes(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """POST import with valid path returns 202; poll until import run completes."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    _setup_templates(tmp_path, monkeypatch)

    response = client.post("/api/v1/import", json={"path": "valid.csv"})
    assert response.status_code == 202
    body = response.json()
    assert "import_run_id" in body
    assert body.get("status") == "running"
    run_id = body["import_run_id"]

    final = _poll_import_run(run_id)
    assert final["status"] in ("completed", "failed")


@pytest.mark.integration
def test_scan_mutex_409(database_url: str | None) -> None:
    """Second POST /scan while a scan is running returns 409 Conflict."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    _reset_stuck_running_scans()

    first = client.post("/api/v1/scan")
    assert first.status_code == 202

    second = client.post("/api/v1/scan")
    assert second.status_code == 409
    assert "already" in second.json()["detail"].lower()

    _reset_stuck_running_scans()


@pytest.mark.integration
def test_import_path_traversal_rejected(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """POST import with traversal path returns 400."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    templates = tmp_path / "templates"
    templates.mkdir()
    monkeypatch.setattr(deps, "TEMPLATES_ROOT", templates)

    response = client.post(
        "/api/v1/import",
        json={"path": "../../../etc/passwd"},
    )
    assert response.status_code == 400


@pytest.mark.integration
def test_workflow_returns_two_run_ids(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """POST workflow returns 202 with import_run_id and scan_run_id."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    _reset_stuck_running_scans()
    _setup_templates(tmp_path, monkeypatch)
    data_root = tmp_path / "Student"
    shutil.copytree(FIXTURES_DIR, data_root)
    monkeypatch.setenv("DATA_ROOT", str(data_root))

    response = client.post(
        "/api/v1/workflow/import-and-scan",
        json={"path": "valid.csv"},
    )
    assert response.status_code == 202
    body = response.json()
    assert isinstance(body.get("import_run_id"), int)
    assert isinstance(body.get("scan_run_id"), int)
    assert body.get("status") == "running"
