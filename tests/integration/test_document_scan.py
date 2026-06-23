"""Integration tests for document scan linking (LINK-01, LINK-02, LINK-05)."""

from __future__ import annotations

from pathlib import Path

import pytest
from sqlalchemy import select

from spcs.models.document_types import DocumentType
from spcs.models.scan_runs import ScanRun
from spcs.models.student_documents import StudentDocument
from spcs.models.students import Student

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "Student"


def _ensure_student(session, student_number: str) -> None:
    """Insert a minimal student row when absent."""
    existing = session.get(Student, student_number)
    if existing is None:
        session.add(
            Student(
                student_number=student_number,
                full_name=f"Test {student_number}",
            )
        )
        session.commit()


@pytest.mark.integration
def test_scan_links_matched_files(
    database_url: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scan links AC001234.pdf to student 001234 academic document type (LINK-02)."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    monkeypatch.setenv("DATA_ROOT", str(FIXTURES_DIR))

    from spcs.db.session import SessionLocal
    from spcs.services.document_scan import DocumentScanService

    session = SessionLocal()
    try:
        _ensure_student(session, "001234")
        academic_type = session.scalar(
            select(DocumentType).where(DocumentType.code == "academic")
        )
        assert academic_type is not None
    finally:
        session.close()

    service = DocumentScanService()
    result = service.run()

    assert result.files_linked >= 1
    assert result.scan_run_id > 0

    session = SessionLocal()
    try:
        link = session.scalar(
            select(StudentDocument).where(
                StudentDocument.student_number == "001234",
                StudentDocument.document_type_id == academic_type.id,
            )
        )
        assert link is not None
        assert "AC001234.pdf" in link.relative_path
        assert link.last_seen_at is not None

        scan_run = session.get(ScanRun, result.scan_run_id)
        assert scan_run is not None
        assert scan_run.files_linked is not None
        assert scan_run.files_linked >= 1
    finally:
        session.close()


@pytest.mark.integration
def test_scan_persists_orphans(
    database_url: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Orphan R999999.pdf persisted with scan_run_id per D-07/D-08."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    monkeypatch.setenv("DATA_ROOT", str(FIXTURES_DIR))

    from spcs.db.session import SessionLocal
    from spcs.services.document_scan import DocumentScanService

    session = SessionLocal()
    try:
        orphan_student = session.get(Student, "999999")
        assert orphan_student is None
    finally:
        session.close()

    service = DocumentScanService()
    result = service.run()

    assert result.orphans_found >= 1
    assert result.scan_run_id > 0

    from spcs.models.scan_orphans import ScanOrphan

    session = SessionLocal()
    try:
        orphan = session.scalar(
            select(ScanOrphan).where(
                ScanOrphan.scan_run_id == result.scan_run_id,
                ScanOrphan.relative_path.like("%999999%"),
            )
        )
        assert orphan is not None
        assert orphan.document_type_code == "reference"
        assert orphan.detected_at is not None

        scan_run = session.get(ScanRun, result.scan_run_id)
        assert scan_run is not None
        assert scan_run.orphans_found is not None
        assert scan_run.orphans_found >= 1
    finally:
        session.close()
