"""Integration tests for student CSV import (STUD-01, STUD-04)."""

from pathlib import Path

import pytest
from sqlalchemy import func, select

from spcs.models.students import Student

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "csv"
VALID_CSV = FIXTURES_DIR / "valid.csv"


@pytest.mark.integration
def test_import_valid_csv(database_url: str | None) -> None:
    """Import valid.csv creates students with normalized student_number."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal
    from spcs.services.student_import import StudentImportService

    session = SessionLocal()
    try:
        count_before = session.scalar(select(func.count()).select_from(Student)) or 0
    finally:
        session.close()

    service = StudentImportService()
    result = service.run(VALID_CSV)

    assert result.rejected == 0
    assert result.header_error is False

    session = SessionLocal()
    try:
        count_after = session.scalar(select(func.count()).select_from(Student)) or 0
        assert count_after >= count_before + 2

        student = session.scalar(
            select(Student).where(Student.student_number == "011018")
        )
        assert student is not None
        assert student.full_name == "Jane Doe"
    finally:
        session.close()
