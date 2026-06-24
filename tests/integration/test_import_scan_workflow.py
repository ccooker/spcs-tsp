"""Integration tests for ENH-01 import-and-scan combo workflow."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from sqlalchemy import delete, func, select

from spcs.models.student_documents import StudentDocument
from spcs.models.students import Student

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "Student"
VALID_CSV = Path(__file__).resolve().parent.parent / "fixtures" / "csv" / "valid.csv"
TEST_STUDENT_NUMBERS = ("011018", "220019")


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
    """Copy fixture tree to tmp_path for isolated scan scenarios."""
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


def _reset_test_students(session) -> None:
    """Remove combo-test students and their document links for a clean run."""
    session.execute(
        delete(StudentDocument).where(
            StudentDocument.student_number.in_(TEST_STUDENT_NUMBERS)
        )
    )
    session.execute(
        delete(Student).where(Student.student_number.in_(TEST_STUDENT_NUMBERS))
    )
    session.commit()


@pytest.mark.integration
def test_combo_import_then_scan(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Combo workflow imports CSV then scans fixtures, producing linked documents."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal
    from spcs.services.import_scan_workflow import ImportScanWorkflow

    data_root = _copy_fixtures_to(tmp_path)
    monkeypatch.setenv("DATA_ROOT", str(data_root))

    session = SessionLocal()
    try:
        _reset_test_students(session)
    finally:
        session.close()

    result = ImportScanWorkflow().run(VALID_CSV)

    assert result.succeeded is True
    assert result.import_result.rejected == 0
    assert result.scan_result is not None
    assert result.import_result.import_id > 0
    assert result.scan_result.scan_run_id > 0

    session = SessionLocal()
    try:
        assert _count_pairs_for_students(session, TEST_STUDENT_NUMBERS) > 0
        assert _count_student_document_pairs(session) > 0
    finally:
        session.close()


@pytest.mark.integration
def test_combo_equivalent_to_sequential(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Combo produces same link state and scan metrics as import students then scan documents.

    Stale-link reconciliation maps to links_cleared and links_updated in ScanResult
    (ROADMAP terminology for idempotent re-scan).
    """
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal
    from spcs.services.document_scan import DocumentScanService
    from spcs.services.import_scan_workflow import ImportScanWorkflow
    from spcs.services.student_import import StudentImportService

    data_root_sequential = _copy_fixtures_to(tmp_path / "sequential")
    data_root_combo = _copy_fixtures_to(tmp_path / "combo")

    session = SessionLocal()
    try:
        _reset_test_students(session)
    finally:
        session.close()

    monkeypatch.setenv("DATA_ROOT", str(data_root_sequential))
    sequential_import = StudentImportService().run(VALID_CSV)
    sequential_scan = DocumentScanService().run()

    session = SessionLocal()
    try:
        sequential_pairs = _count_pairs_for_students(session, TEST_STUDENT_NUMBERS)
    finally:
        session.close()

    session = SessionLocal()
    try:
        _reset_test_students(session)
    finally:
        session.close()

    monkeypatch.setenv("DATA_ROOT", str(data_root_combo))
    combo = ImportScanWorkflow().run(VALID_CSV)

    session = SessionLocal()
    try:
        combo_pairs = _count_pairs_for_students(session, TEST_STUDENT_NUMBERS)
    finally:
        session.close()

    assert combo.succeeded is True
    assert combo.scan_result is not None
    assert combo_pairs == sequential_pairs
    assert combo_pairs > 0

    assert combo.import_result.accepted == sequential_import.accepted
    assert combo.import_result.rejected == sequential_import.rejected

    combo_scan = combo.scan_result
    assert combo_scan.files_linked == sequential_scan.files_linked
    assert combo_scan.orphans_found == sequential_scan.orphans_found
    assert combo_scan.links_cleared == sequential_scan.links_cleared
    assert combo_scan.links_updated == sequential_scan.links_updated
