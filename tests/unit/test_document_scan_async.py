"""Unit tests for DocumentScanService begin/execute and scan mutex (API-03, D-08)."""

from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://spcs:changeme@localhost:5432/spcs")
os.environ.setdefault("DATA_ROOT", "/data/Student")


def _make_session_mock(*, next_id: int = 1) -> MagicMock:
    session = MagicMock()
    id_counter = {"value": next_id}

    def add_side_effect(obj):
        if hasattr(obj, "id") and getattr(obj, "id", None) is None:
            obj.id = id_counter["value"]
            id_counter["value"] += 1

    session.add.side_effect = add_side_effect
    return session


@patch("spcs.services.document_scan.SessionLocal")
def test_begin_scan_run_returns_id(mock_session_local: MagicMock) -> None:
    """begin_scan_run creates running scan_runs row and returns ID."""
    session = _make_session_mock()
    session.scalar.return_value = None
    mock_session_local.return_value = session

    from spcs.models.scan_runs import ScanRun
    from spcs.services.document_scan import DocumentScanService

    service = DocumentScanService()
    run_id = service.begin_scan_run()

    assert run_id == 1
    added = session.add.call_args_list[0].args[0]
    assert isinstance(added, ScanRun)
    assert added.status == "running"
    session.commit.assert_called()


@patch("spcs.services.document_scan.SessionLocal")
def test_begin_scan_run_raises_when_scan_running(mock_session_local: MagicMock) -> None:
    """Concurrent scan attempts raise ScanAlreadyRunningError."""
    session = _make_session_mock()
    session.scalar.return_value = 99
    mock_session_local.return_value = session

    from spcs.services.document_scan import DocumentScanService, ScanAlreadyRunningError

    service = DocumentScanService()
    with pytest.raises(ScanAlreadyRunningError, match="already in progress"):
        service.begin_scan_run()

    session.add.assert_not_called()


@patch("spcs.services.document_scan.SessionLocal")
def test_execute_scan_rechecks_mutex(mock_session_local: MagicMock) -> None:
    """execute_scan rejects when another scan is running with different ID."""
    session = _make_session_mock()
    session.scalar.return_value = 99
    mock_session_local.return_value = session

    from spcs.services.document_scan import DocumentScanService, ScanAlreadyRunningError

    service = DocumentScanService()
    with pytest.raises(ScanAlreadyRunningError):
        service.execute_scan(1)


@patch("spcs.services.document_scan.SessionLocal")
def test_run_wrapper_calls_begin_then_execute(mock_session_local: MagicMock) -> None:
    """run() delegates to begin_scan_run then execute_scan for CLI compat."""
    session = _make_session_mock()
    mock_session_local.return_value = session

    from spcs.services.document_scan import DocumentScanService

    service = DocumentScanService()
    with (
        patch.object(service, "begin_scan_run", return_value=7) as mock_begin,
        patch.object(service, "execute_scan") as mock_execute,
    ):
        mock_execute.return_value = MagicMock(scan_run_id=7)
        service.run()

    mock_begin.assert_called_once_with()
    mock_execute.assert_called_once_with(7)
