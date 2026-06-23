"""Unit tests for StudentImportService validation pipeline."""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://spcs:changeme@localhost:5432/spcs")
os.environ.setdefault("DATA_ROOT", "/data/Student")

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "csv"
BAD_DATE_CSV = FIXTURES_DIR / "bad_date.csv"
BAD_HEADER_CSV = FIXTURES_DIR / "bad_header.csv"
DUPLICATE_CSV = FIXTURES_DIR / "duplicate.csv"
MISSING_REQUIRED_CSV = FIXTURES_DIR / "missing_required.csv"


def _make_session_mock() -> MagicMock:
    session = MagicMock()

    def add_side_effect(obj):
        if hasattr(obj, "id") and getattr(obj, "id", None) is None:
            obj.id = 1

    session.add.side_effect = add_side_effect
    return session


@patch("spcs.services.student_import.SessionLocal")
def test_rejects_invalid_rows(mock_session_local: MagicMock) -> None:
    """Invalid rows record import_errors and skip upsert per D-15."""
    session = _make_session_mock()
    mock_session_local.return_value = session

    from spcs.services.student_import import StudentImportService

    service = StudentImportService()
    result = service.run(BAD_DATE_CSV)

    assert result.rejected > 0
    assert result.accepted == 0
    assert result.updated == 0
    session.execute.assert_not_called()


@patch("spcs.services.student_import.SessionLocal")
def test_header_mismatch_zero_rows(mock_session_local: MagicMock) -> None:
    """Header mismatch fails before staging with zero production writes per D-04."""
    session = _make_session_mock()
    mock_session_local.return_value = session

    from spcs.services.student_import import StudentImportService

    service = StudentImportService()
    result = service.run(BAD_HEADER_CSV)

    assert result.header_error is True
    assert result.rejected == 1
    assert result.accepted == 0
    session.execute.assert_not_called()

    staging_adds = [
        call.args[0]
        for call in session.add.call_args_list
        if call.args[0].__class__.__name__ == "StudentsStaging"
    ]
    assert len(staging_adds) == 0


@patch("spcs.services.student_import.SessionLocal")
def test_duplicate_rows_quarantine_all(mock_session_local: MagicMock) -> None:
    """In-batch duplicate student_numbers quarantine every conflicting row per D-13."""
    session = _make_session_mock()
    mock_session_local.return_value = session

    from spcs.services.student_import import StudentImportService

    service = StudentImportService()
    result = service.run(DUPLICATE_CSV)

    assert result.rejected >= 2
    assert result.accepted == 0
    assert result.updated == 0
    error_rows = {row_no for row_no, _ in result.errors}
    assert 2 in error_rows
    assert 3 in error_rows
    session.execute.assert_not_called()


@patch("spcs.services.student_import.SessionLocal")
def test_missing_required_rejects_row(mock_session_local: MagicMock) -> None:
    """Blank full_name with valid student_number is rejected per D-09."""
    session = _make_session_mock()
    mock_session_local.return_value = session

    from spcs.services.student_import import StudentImportService

    service = StudentImportService()
    result = service.run(MISSING_REQUIRED_CSV)

    assert result.rejected == 1
    assert result.accepted == 0
    session.execute.assert_not_called()
