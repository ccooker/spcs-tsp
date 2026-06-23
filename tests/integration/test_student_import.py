"""Integration tests for student CSV import (STUD-01, STUD-04, STUD-05)."""

from pathlib import Path

import pytest
from sqlalchemy import func, select

from spcs.models.import_errors import ImportError as ImportErrorRow
from spcs.models.import_runs import ImportRun
from spcs.models.students import Student

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "csv"
VALID_CSV = FIXTURES_DIR / "valid.csv"
BAD_DATE_CSV = FIXTURES_DIR / "bad_date.csv"
REIMPORT_UPDATE_CSV = FIXTURES_DIR / "reimport_update.csv"
REIMPORT_BLANK_CSV = FIXTURES_DIR / "reimport_blank.csv"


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
    assert result.accepted == 2

    session = SessionLocal()
    try:
        count_after = session.scalar(select(func.count()).select_from(Student)) or 0
        assert count_after >= count_before

        student = session.scalar(
            select(Student).where(Student.student_number == "011018")
        )
        assert student is not None
        assert student.full_name == "Jane Doe"

        other = session.scalar(
            select(Student).where(Student.student_number == "220019")
        )
        assert other is not None
    finally:
        session.close()


@pytest.mark.integration
def test_import_summary_and_errors(database_url: str | None) -> None:
    """Failed import persists import_errors and leaves students unchanged per D-15/D-16."""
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
    result = service.run(BAD_DATE_CSV)

    assert result.rejected > 0
    assert result.accepted == 0
    assert result.updated == 0
    assert result.header_error is False
    assert result.import_id > 0

    session = SessionLocal()
    try:
        import_run = session.get(ImportRun, result.import_id)
        assert import_run is not None
        assert import_run.status == "failed"
        assert import_run.error_count == result.rejected
        assert import_run.success_count == 0

        db_errors = session.scalars(
            select(ImportErrorRow).where(ImportErrorRow.import_id == result.import_id)
        ).all()
        assert len(db_errors) >= 1
        assert any(err.row_no >= 2 for err in db_errors)
        assert all(err.error_message for err in db_errors)

        count_after = session.scalar(select(func.count()).select_from(Student)) or 0
        assert count_after == count_before
    finally:
        session.close()


@pytest.mark.integration
def test_reimport_upserts(database_url: str | None) -> None:
    """Re-import updates existing student without duplicate row (STUD-03)."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal
    from spcs.services.student_import import StudentImportService

    service = StudentImportService()

    service.run(VALID_CSV)

    session = SessionLocal()
    try:
        student_before = session.scalar(
            select(Student).where(Student.student_number == "011018")
        )
        assert student_before is not None
        updated_at_before = student_before.updated_at
    finally:
        session.close()

    result = service.run(REIMPORT_UPDATE_CSV)

    assert result.created == 0
    assert result.updated == 1
    assert result.rejected == 0

    session = SessionLocal()
    try:
        count = session.scalar(select(func.count()).select_from(Student)) or 0
        assert count >= 2

        student = session.scalar(
            select(Student).where(Student.student_number == "011018")
        )
        assert student is not None
        assert student.full_name == "Jane Doe Updated"
        assert student.class_name == "4A"
        assert student.updated_at is not None
        assert student.updated_at >= updated_at_before
    finally:
        session.close()


@pytest.mark.integration
def test_reimport_blank_keeps_existing(database_url: str | None) -> None:
    """Blank optional fields on re-import preserve existing DB values per D-14."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal
    from spcs.services.student_import import StudentImportService

    service = StudentImportService()

    service.run(VALID_CSV)
    service.run(REIMPORT_UPDATE_CSV)
    result = service.run(REIMPORT_BLANK_CSV)

    assert result.updated == 1
    assert result.created == 0
    assert result.rejected == 0

    session = SessionLocal()
    try:
        student = session.scalar(
            select(Student).where(Student.student_number == "011018")
        )
        assert student is not None
        assert student.full_name == "Jane Doe Updated"
        assert student.class_name == "4A"
        assert student.year == "2025"
    finally:
        session.close()
