"""Integration tests for document scan linking (LINK-01, LINK-02, LINK-05)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from sqlalchemy import func, select

from spcs.models.document_types import DocumentType
from spcs.models.scan_orphans import ScanOrphan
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


def _copy_fixtures_to(tmp_path: Path) -> Path:
    """Copy fixture tree to tmp_path for destructive stale/move scenarios."""
    target = tmp_path / "Student"
    shutil.copytree(FIXTURES_DIR, target)
    return target


def _count_student_document_pairs(session) -> int:
    """Count distinct (student_number, document_type_id) link pairs."""
    return session.scalar(
        select(func.count())
        .select_from(
            select(StudentDocument.student_number, StudentDocument.document_type_id)
            .distinct()
            .subquery()
        )
    ) or 0


def _count_pairs_for_students(session, student_numbers: tuple[str, ...]) -> int:
    """Count distinct link pairs for the given student numbers."""
    return session.scalar(
        select(func.count())
        .select_from(
            select(StudentDocument.student_number, StudentDocument.document_type_id)
            .where(StudentDocument.student_number.in_(student_numbers))
            .distinct()
            .subquery()
        )
    ) or 0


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


@pytest.mark.integration
def test_scan_idempotent(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Second scan produces same link count with no duplicate pairs (LINK-04)."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    test_students = ("001234", "011018")
    data_root = _copy_fixtures_to(tmp_path)
    monkeypatch.setenv("DATA_ROOT", str(data_root))

    from spcs.db.session import SessionLocal
    from spcs.services.document_scan import DocumentScanService

    session = SessionLocal()
    try:
        for student_number in test_students:
            _ensure_student(session, student_number)
    finally:
        session.close()

    service = DocumentScanService()
    first = service.run()
    assert first.files_linked >= 1

    session = SessionLocal()
    try:
        count_after_first = _count_pairs_for_students(session, test_students)
        assert count_after_first >= 1
    finally:
        session.close()

    second = service.run()
    assert second.links_cleared == 0
    assert second.links_updated == 0

    session = SessionLocal()
    try:
        count_after_second = _count_pairs_for_students(session, test_students)
        assert count_after_second == count_after_first

        pairs = session.execute(
            select(StudentDocument.student_number, StudentDocument.document_type_id).where(
                StudentDocument.student_number.in_(test_students)
            )
        ).all()
        unique_pairs = {(sn, dt_id) for sn, dt_id in pairs}
        assert len(unique_pairs) == len(pairs)
    finally:
        session.close()


@pytest.mark.integration
def test_rescan_idempotent(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """COMP-05: on-demand re-scan via scan documents is idempotent (LINK-04)."""
    test_scan_idempotent(database_url, monkeypatch, tmp_path)


@pytest.mark.integration
def test_scan_clears_stale_link(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Missing file on disk removes student_documents row on re-scan (D-04)."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    data_root = _copy_fixtures_to(tmp_path)
    monkeypatch.setenv("DATA_ROOT", str(data_root))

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
    service.run()

    session = SessionLocal()
    try:
        link = session.scalar(
            select(StudentDocument).where(
                StudentDocument.student_number == "001234",
                StudentDocument.document_type_id == academic_type.id,
            )
        )
        assert link is not None
    finally:
        session.close()

    academic_file = data_root / "Academic" / "AC001234.pdf"
    assert academic_file.is_file()
    academic_file.unlink()

    result = service.run()
    assert result.links_cleared >= 1

    session = SessionLocal()
    try:
        link = session.scalar(
            select(StudentDocument).where(
                StudentDocument.student_number == "001234",
                StudentDocument.document_type_id == academic_type.id,
            )
        )
        assert link is None
    finally:
        session.close()


@pytest.mark.integration
def test_scan_updates_moved_path(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Canonical file at new relative location updates relative_path (D-05)."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    data_root = _copy_fixtures_to(tmp_path)
    nested_picture = data_root / "Picture" / "Archive" / "2024" / "011018.jpg"
    flat_jpeg = data_root / "Picture" / "011018.jpeg"
    assert nested_picture.is_file()

    if flat_jpeg.is_file():
        flat_jpeg.unlink()

    monkeypatch.setenv("DATA_ROOT", str(data_root))

    from spcs.db.session import SessionLocal
    from spcs.services.document_scan import DocumentScanService

    session = SessionLocal()
    try:
        _ensure_student(session, "011018")
        picture_type = session.scalar(
            select(DocumentType).where(DocumentType.code == "picture")
        )
        assert picture_type is not None
    finally:
        session.close()

    service = DocumentScanService()
    service.run()

    session = SessionLocal()
    try:
        link = session.scalar(
            select(StudentDocument).where(
                StudentDocument.student_number == "011018",
                StudentDocument.document_type_id == picture_type.id,
            )
        )
        assert link is not None
        assert "Archive/2024/011018.jpg" in link.relative_path
        nested_path = link.relative_path
    finally:
        session.close()

    flat_target = data_root / "Picture" / "011018.jpg"
    flat_target.parent.mkdir(parents=True, exist_ok=True)
    nested_picture.rename(flat_target)

    result = service.run()
    assert result.links_updated >= 1

    session = SessionLocal()
    try:
        link = session.scalar(
            select(StudentDocument).where(
                StudentDocument.student_number == "011018",
                StudentDocument.document_type_id == picture_type.id,
            )
        )
        assert link is not None
        assert link.relative_path != nested_path
        assert link.relative_path.endswith("Picture/011018.jpg")
    finally:
        session.close()
