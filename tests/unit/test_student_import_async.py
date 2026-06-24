"""Unit tests for StudentImportService begin/execute async handoff (API-03)."""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://spcs:changeme@localhost:5432/spcs")
os.environ.setdefault("DATA_ROOT", "/data/Student")

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "csv"
VALID_CSV = FIXTURES_DIR / "valid.csv"


def _make_session_mock(*, next_id: int = 1) -> MagicMock:
    session = MagicMock()
    id_counter = {"value": next_id}

    def add_side_effect(obj):
        if hasattr(obj, "id") and getattr(obj, "id", None) is None:
            obj.id = id_counter["value"]
            id_counter["value"] += 1

    session.add.side_effect = add_side_effect
    return session


@patch("spcs.services.student_import.SessionLocal")
def test_begin_import_run_returns_id_before_execute(mock_session_local: MagicMock) -> None:
    """begin_import_run returns import_run_id before CSV parsing completes."""
    begin_session = _make_session_mock()
    execute_session = _make_session_mock(next_id=2)
    mock_session_local.side_effect = [begin_session, execute_session]

    from spcs.models.import_runs import ImportRun
    from spcs.services.student_import import StudentImportService

    service = StudentImportService()
    run_id = service.begin_import_run(VALID_CSV)

    assert run_id == 1
    added = begin_session.add.call_args_list[0].args[0]
    assert isinstance(added, ImportRun)
    assert added.status == "running"
    assert added.source_filename == VALID_CSV.name
    begin_session.commit.assert_called()
    execute_session.add.assert_not_called()


@patch("spcs.services.student_import.SessionLocal")
def test_run_wrapper_calls_begin_then_execute(mock_session_local: MagicMock) -> None:
    """run() delegates to begin_import_run then execute_import for CLI compat."""
    session = _make_session_mock()
    mock_session_local.return_value = session

    from spcs.services.student_import import StudentImportService

    service = StudentImportService()
    with (
        patch.object(service, "begin_import_run", return_value=42) as mock_begin,
        patch.object(service, "execute_import") as mock_execute,
    ):
        mock_execute.return_value = MagicMock(import_id=42)
        service.run(VALID_CSV)

    mock_begin.assert_called_once_with(VALID_CSV)
    mock_execute.assert_called_once_with(42, VALID_CSV)


@patch("spcs.services.student_import._log_import_event")
@patch("spcs.services.student_import.SessionLocal")
def test_begin_then_execute_preserves_import_result(
    mock_session_local: MagicMock, mock_log: MagicMock
) -> None:
    """Sequential begin+execute produces same import_id on result."""
    begin_session = _make_session_mock()
    execute_session = _make_session_mock(next_id=1)
    call_count = {"n": 0}

    def session_factory():
        call_count["n"] += 1
        return begin_session if call_count["n"] == 1 else execute_session

    mock_session_local.side_effect = session_factory

    from spcs.models.import_runs import ImportRun
    from spcs.services.student_import import StudentImportService

    service = StudentImportService()
    run_id = service.begin_import_run(VALID_CSV)

    import_run = ImportRun(
        id=run_id,
        started_at=begin_session.add.call_args_list[0].args[0].started_at,
        source_filename=VALID_CSV.name,
        status="running",
    )
    execute_session.get.return_value = import_run

    with patch.object(service, "_read_csv", return_value=([], None)):
        result = service.execute_import(run_id, VALID_CSV)

    assert result.import_id == run_id
    assert result.source_filename == VALID_CSV.name
