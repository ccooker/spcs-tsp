"""Student number normalization for CSV import and file linking."""

from __future__ import annotations

import re


def normalize_student_number(raw: str) -> str:
    """Normalize a raw CSV student_number to 6-digit zero-padded text.

    Raises ValueError when empty, non-digit, or longer than 6 digits.
    """
    cleaned = raw.strip()
    if not cleaned:
        raise ValueError("student_number is required")
    if not re.fullmatch(r"\d+", cleaned):
        raise ValueError("student_number must contain digits only")
    if len(cleaned) > 6:
        raise ValueError("student_number exceeds 6 digits")
    return cleaned.zfill(6)
