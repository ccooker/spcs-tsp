"""Unit tests for student number normalization (STUD-04, D-05–D-07)."""

import pytest

from spcs.services.student_number import normalize_student_number


def test_pad_to_six_digits() -> None:
    """Numeric IDs left-pad to 6 digits (11018 → 011018)."""
    assert normalize_student_number("11018") == "011018"


def test_rejects_non_digits() -> None:
    """student_number must contain digits only."""
    with pytest.raises(ValueError, match="digits only"):
        normalize_student_number("abc")


def test_rejects_empty_string() -> None:
    """Empty student_number is rejected."""
    with pytest.raises(ValueError):
        normalize_student_number("")


def test_rejects_longer_than_six_digits() -> None:
    """student_number longer than 6 digits is rejected."""
    with pytest.raises(ValueError, match="6 digits"):
        normalize_student_number("1234567")
