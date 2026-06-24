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


def _make_cohort_session_mock(rows: list[dict]) -> MagicMock:
    session = MagicMock()
    result = MagicMock()
    result.mappings.return_value.all.return_value = rows
    session.execute.return_value = result
    return session


@patch("spcs.services.completeness.SessionLocal")
def test_missing_types_includes_all_absent(mock_session_local: MagicMock) -> None:
    """Cohort missing_types lists all absent folder_name values per COMP-02/D-06."""
    rows = [
        {
            "student_number": "001234",
            "full_name": "Never Scanned",
            "class_name": "10A",
            "year": "2026",
            "score": "0/6",
            "status": "Incomplete",
            "missing_types_raw": (
                "Picture, Academic, ECA, Reference, Testimonial, Transcript"
            ),
        }
    ]
    mock_session_local.return_value = _make_cohort_session_mock(rows)

    from spcs.services.completeness import CompletenessService

    service = CompletenessService()
    cohort = service.get_cohort(None, None)

    assert len(cohort) == 1
    assert cohort[0].missing_types == (
        "Picture, Academic, ECA, Reference, Testimonial, Transcript"
    )


@patch("spcs.services.completeness.SessionLocal")
def test_cohort_empty_missing_types_dash(mock_session_local: MagicMock) -> None:
    """Complete students show em-dash in missing_types column per D-12."""
    rows = [
        {
            "student_number": "001235",
            "full_name": "Complete Student",
            "class_name": "10A",
            "year": "2026",
            "score": "6/6",
            "status": "Complete",
            "missing_types_raw": "",
        }
    ]
    mock_session_local.return_value = _make_cohort_session_mock(rows)

    from spcs.services.completeness import CompletenessService

    service = CompletenessService()
    cohort = service.get_cohort(None, None)

    assert cohort[0].status == "Complete"
    assert cohort[0].missing_types == "—"


@patch("spcs.services.completeness.SessionLocal")
def test_cohort_score_format(mock_session_local: MagicMock) -> None:
    """Cohort score column uses present_count/6 format per D-07."""
    rows = [
        {
            "student_number": "001236",
            "full_name": "Partial Student",
            "class_name": "10B",
            "year": "2026",
            "score": "4/6",
            "status": "Incomplete",
            "missing_types_raw": "Picture, Academic",
        }
    ]
    mock_session_local.return_value = _make_cohort_session_mock(rows)

    from spcs.services.completeness import CompletenessService

    service = CompletenessService()
    cohort = service.get_cohort("10B", "2026")

    assert cohort[0].score == "4/6"
