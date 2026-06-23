"""Unit tests for StudentCsvRow CSV validation."""

from datetime import date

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
