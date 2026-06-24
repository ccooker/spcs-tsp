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


def _poll_scan_run(run_id: int) -> dict:
    """Poll scan run until status leaves running."""
    deadline = time.monotonic() + _POLL_TIMEOUT_SEC
    while time.monotonic() < deadline:
        response = client.get(f"/api/v1/scan-runs/{run_id}")
        assert response.status_code == 200
        payload = response.json()
        if payload.get("status") not in (None, "running"):
            return payload
        time.sleep(_POLL_INTERVAL_SEC)
    raise AssertionError(f"scan run {run_id} did not complete within {_POLL_TIMEOUT_SEC}s")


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
    assert final["id"] == run_id
    assert "source_filename" in final


@pytest.mark.integration
def test_scan_mutex_409(database_url: str | None, monkeypatch: pytest.MonkeyPatch) -> None:
    """Second POST /scan while a scan is running returns 409 Conflict."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    monkeypatch.setenv("DATA_ROOT", str(FIXTURES_DIR))

    first = client.post("/api/v1/scan")
    assert first.status_code == 202
    run_id = first.json()["scan_run_id"]

    second = client.post("/api/v1/scan")
    assert second.status_code == 409
    assert "already" in second.json()["detail"].lower()

    final = _poll_scan_run(run_id)
    assert final["status"] in ("completed", "failed")


@pytest.mark.integration
def test_scan_poll_completes(
    database_url: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """GET scan-runs/{id} returns terminal completed status with metrics."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    monkeypatch.setenv("DATA_ROOT", str(FIXTURES_DIR))

    response = client.post("/api/v1/scan")
    assert response.status_code == 202
    run_id = response.json()["scan_run_id"]

    final = _poll_scan_run(run_id)
    assert final["status"] == "completed"
    assert final["id"] == run_id
    assert final["completed_at"] is not None
    assert isinstance(final.get("files_scanned"), int)


@pytest.mark.integration
def test_scan_failure_marks_failed(
    database_url: str | None, monkeypatch: pytest.MonkeyPatch, tmp_path: Path
) -> None:
    """Scan with invalid DATA_ROOT reaches failed status and releases mutex."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    missing_root = tmp_path / "missing-data-root"
    monkeypatch.setenv("DATA_ROOT", str(missing_root))

    response = client.post("/api/v1/scan")
    assert response.status_code == 202
    run_id = response.json()["scan_run_id"]

    final = _poll_scan_run(run_id)
    assert final["status"] == "failed"
    assert final["completed_at"] is not None

    follow_up = client.post("/api/v1/scan")
    assert follow_up.status_code == 202


@pytest.mark.integration
def test_scan_mutex_released_after_completion(
    database_url: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Second POST /scan succeeds after the first scan reaches a terminal state."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    monkeypatch.setenv("DATA_ROOT", str(FIXTURES_DIR))

    first = client.post("/api/v1/scan")
    assert first.status_code == 202
    _poll_scan_run(first.json()["scan_run_id"])

    second = client.post("/api/v1/scan")
    assert second.status_code == 202


@pytest.mark.integration
def test_import_unexpected_failure_marks_failed(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Unexpected I/O during import leaves import run in failed status."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    _setup_templates(tmp_path, monkeypatch)

    from spcs.services.student_import import StudentImportService

    def _raise_io_error(self, path):  # noqa: ANN001, ARG001
        raise OSError("simulated read failure")

    monkeypatch.setattr(StudentImportService, "_read_csv", _raise_io_error)

    response = client.post("/api/v1/import", json={"path": "valid.csv"})
    assert response.status_code == 202
    run_id = response.json()["import_run_id"]

    final = _poll_import_run(run_id)
    assert final["status"] == "failed"
    assert final["completed_at"] is not None


@pytest.mark.integration
def test_run_poll_not_found(database_url: str | None) -> None:
    """Unknown import and scan run IDs return 404."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    import_response = client.get("/api/v1/import-runs/999999999")
    assert import_response.status_code == 404
    assert import_response.json()["detail"] == "Import run not found"

    scan_response = client.get("/api/v1/scan-runs/999999999")
    assert scan_response.status_code == 404
    assert scan_response.json()["detail"] == "Scan run not found"


@pytest.mark.integration
def test_workflow_409_when_scan_running(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """POST workflow while scan mutex is held returns 409 Conflict."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    _setup_templates(tmp_path, monkeypatch)
    monkeypatch.setenv("DATA_ROOT", str(FIXTURES_DIR))

    scan = client.post("/api/v1/scan")
    assert scan.status_code == 202
    scan_run_id = scan.json()["scan_run_id"]

    workflow = client.post(
        "/api/v1/workflow/import-and-scan",
        json={"path": "valid.csv"},
    )
    assert workflow.status_code == 409
    assert "already" in workflow.json()["detail"].lower()

    final = _poll_scan_run(scan_run_id)
    assert final["status"] in ("completed", "failed")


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

    import_final = _poll_import_run(body["import_run_id"])
    assert import_final["status"] in ("completed", "failed")
    scan_final = _poll_scan_run(body["scan_run_id"])
    assert scan_final["status"] in ("completed", "failed", "skipped")
