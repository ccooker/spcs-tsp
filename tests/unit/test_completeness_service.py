"""Unit tests for CompletenessService checklist mapping."""

from __future__ import annotations

import os
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://spcs:changeme@localhost:5432/spcs")
os.environ.setdefault("DATA_ROOT", "/data/Student")


def _make_session_mock(
    *,
    student_row: dict | None,
    checklist_rows: list[dict],
) -> MagicMock:
    session = MagicMock()
    execute_results = []

    if student_row is not None:
        student_result = MagicMock()
        student_result.mappings.return_value.first.return_value = student_row
        execute_results.append(student_result)

    checklist_result = MagicMock()
    checklist_result.mappings.return_value.all.return_value = checklist_rows
    execute_results.append(checklist_result)

    session.execute.side_effect = execute_results
    return session


@patch("spcs.services.completeness.SessionLocal")
def test_checklist_path_column_missing_label(mock_session_local: MagicMock) -> None:
    """Absent checklist rows show MISSING in path column per D-16."""
    checklist_rows = [
        {
            "document_type_name": "Picture",
            "is_present": False,
            "relative_path": None,
            "sort_order": 1,
        },
        {
            "document_type_name": "Academic",
            "is_present": True,
            "relative_path": "Academic/AC001234.pdf",
            "sort_order": 2,
        },
    ]
    session = _make_session_mock(
        student_row={
            "student_number": "001234",
            "full_name": "Test Student",
            "class_name": "10A",
            "year": "2026",
        },
        checklist_rows=checklist_rows,
    )
    mock_session_local.return_value = session

    from spcs.services.completeness import CompletenessService

    service = CompletenessService()
    header, rows = service.get_checklist("1234")

    assert header.student_number == "001234"
    assert header.score == "1/6"
    assert len(rows) == 2
    assert rows[0].path == "MISSING"
    assert rows[0].status == "Missing"
    assert rows[1].path == "Academic/AC001234.pdf"
    assert rows[1].status == "Present"


@patch("spcs.services.completeness.SessionLocal")
def test_checklist_unknown_student_raises(mock_session_local: MagicMock) -> None:
    """Unknown student number raises StudentNotFoundError."""
    session = MagicMock()
    student_result = MagicMock()
    student_result.mappings.return_value.first.return_value = None
    session.execute.return_value = student_result
    mock_session_local.return_value = session

    from spcs.services.completeness import CompletenessService, StudentNotFoundError

    service = CompletenessService()

    with pytest.raises(StudentNotFoundError, match="001999"):
        service.get_checklist("1999")
