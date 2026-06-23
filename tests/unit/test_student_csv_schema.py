"""Unit tests for StudentCsvRow CSV validation."""

from datetime import date, timedelta

import pytest
from pydantic import ValidationError

from spcs.schemas.student_csv import StudentCsvRow


def test_valid_row_from_fixture_fields() -> None:
    """Valid ISO row parses with normalized student_number."""
    row = StudentCsvRow(
        student_number="11018",
        full_name="Jane Doe",
        class_name="3A",
        year="2024",
        date_of_birth="2010-05-15",
        gender="F",
        contact="555-0100",
        enrollment_date="2024-09-01",
    )
    assert row.student_number == "011018"
    assert row.full_name == "Jane Doe"
    assert row.date_of_birth == date(2010, 5, 15)
    assert row.enrollment_date == date(2024, 9, 1)


def test_rejects_missing_full_name() -> None:
    """full_name is required after placeholder normalization."""
    with pytest.raises(ValidationError, match="full_name"):
        StudentCsvRow(student_number="11018", full_name="")


def test_normalizes_student_number_on_model() -> None:
    """student_number 11018 is zero-padded to 011018."""
    row = StudentCsvRow(student_number="11018", full_name="Jane Doe")
    assert row.student_number == "011018"


def test_accepts_iso_date_format() -> None:
    """ISO 8601 YYYY-MM-DD dates are accepted per D-10."""
    row = StudentCsvRow(
        student_number="11018",
        full_name="Jane Doe",
        date_of_birth="2010-05-15",
    )
    assert row.date_of_birth == date(2010, 5, 15)


def test_rejects_mm_dd_yyyy_date_format() -> None:
    """MM/DD/YYYY date strings are rejected with explicit message per D-10."""
    with pytest.raises(ValidationError, match="ISO 8601 YYYY-MM-DD"):
        StudentCsvRow(
            student_number="11018",
            full_name="Jane Doe",
            date_of_birth="05/15/2010",
        )


def test_rejects_excel_serial_date() -> None:
    """Pure-digit Excel serial dates are rejected per D-10."""
    with pytest.raises(ValidationError, match="Excel serial"):
        StudentCsvRow(
            student_number="11018",
            full_name="Jane Doe",
            date_of_birth="45234",
        )


def test_rejects_future_date_of_birth() -> None:
    """Future date_of_birth is rejected per D-12."""
    tomorrow = (date.today() + timedelta(days=1)).isoformat()
    with pytest.raises(ValidationError, match="date_of_birth must be in the past"):
        StudentCsvRow(
            student_number="11018",
            full_name="Jane Doe",
            date_of_birth=tomorrow,
        )


def test_allows_future_enrollment_date() -> None:
    """Future enrollment_date is allowed per D-12."""
    future = (date.today() + timedelta(days=30)).isoformat()
    row = StudentCsvRow(
        student_number="11018",
        full_name="Jane Doe",
        enrollment_date=future,
    )
    assert row.enrollment_date == date.fromisoformat(future)


@pytest.mark.parametrize("placeholder", ["N/A", "NA", "-", ""])
def test_placeholder_maps_to_none_for_optional_fields(placeholder: str) -> None:
    """Placeholders and empty strings map to NULL for optional fields per D-11."""
    row = StudentCsvRow(
        student_number="11018",
        full_name="Jane Doe",
        class_name=placeholder,
    )
    assert row.class_name is None
