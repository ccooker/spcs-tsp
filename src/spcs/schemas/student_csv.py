"""Pydantic row model and canonical CSV headers for student import."""

from __future__ import annotations

import re
from datetime import date, datetime, timezone

from pydantic import BaseModel, field_validator

from spcs.services.student_number import normalize_student_number

CANONICAL_HEADERS = [
    "student_number",
    "full_name",
    "class_name",
    "year",
    "date_of_birth",
    "gender",
    "contact",
    "enrollment_date",
]

PLACEHOLDERS = {"N/A", "NA", "-"}


class StudentCsvRow(BaseModel):
    """Validated CSV row aligned with the students table columns."""

    student_number: str
    full_name: str
    class_name: str | None = None
    year: str | None = None
    date_of_birth: date | None = None
    gender: str | None = None
    contact: str | None = None
    enrollment_date: date | None = None

    @field_validator("student_number", mode="before")
    @classmethod
    def normalize_id(cls, v: object) -> str:
        if v is None:
            raise ValueError("student_number is required")
        return normalize_student_number(str(v))

    @field_validator("full_name", mode="before")
    @classmethod
    def require_full_name(cls, v: object) -> str:
        if v is None:
            raise ValueError("full_name is required")
        if isinstance(v, str):
            stripped = v.strip()
            if not stripped or stripped.upper() in PLACEHOLDERS:
                raise ValueError("full_name is required")
            return stripped
        return str(v)

    @field_validator(
        "class_name",
        "year",
        "gender",
        "contact",
        "date_of_birth",
        "enrollment_date",
        mode="before",
    )
    @classmethod
    def empty_to_none(cls, v: object) -> object:
        if v is None:
            return None
        if isinstance(v, str):
            stripped = v.strip()
            if not stripped or stripped.upper() in PLACEHOLDERS:
                return None
        return v

    @field_validator("date_of_birth", "enrollment_date", mode="before")
    @classmethod
    def iso_date_only(cls, v: object) -> object:
        if v is None or v == "":
            return None
        if isinstance(v, str):
            if v.isdigit():
                raise ValueError("date must be YYYY-MM-DD, not Excel serial")
            if not re.fullmatch(r"\d{4}-\d{2}-\d{2}", v):
                raise ValueError("date must be ISO 8601 YYYY-MM-DD")
        return v

    @field_validator("date_of_birth")
    @classmethod
    def dob_in_past(cls, v: date | None) -> date | None:
        if v is not None and v >= datetime.now(timezone.utc).date():
            raise ValueError("date_of_birth must be in the past")
        return v
