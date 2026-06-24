"""Integration tests for completeness view and per-student checklist (COMP-01, COMP-02, COMP-04)."""

from __future__ import annotations

import pytest
from sqlalchemy import func, select, text

from spcs.models.document_types import DocumentType
from spcs.models.student_documents import StudentDocument
from spcs.models.students import Student


def _ensure_student(
    session,
    student_number: str,
    *,
    class_name: str | None = None,
    year: str | None = None,
) -> None:
    """Insert a minimal student row when absent."""
    existing = session.get(Student, student_number)
    if existing is None:
        session.add(
            Student(
                student_number=student_number,
                full_name=f"Test {student_number}",
                class_name=class_name,
                year=year,
            )
        )
        session.commit()


def _query_view_rows(session, student_number: str) -> list[dict]:
    """Return completeness_status rows for one student ordered by sort_order."""
    return list(
        session.execute(
            text(
                """
                SELECT document_type_name, sort_order, relative_path, is_present
                FROM completeness_status
                WHERE student_number = :sn
                ORDER BY sort_order
                """
            ),
            {"sn": student_number},
        ).mappings()
    )


@pytest.mark.integration
def test_view_six_rows_per_student(database_url: str | None) -> None:
    """completeness_status returns six rows per student with explicit present/missing flags."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal

    never_scanned = "009901"
    partial = "009902"

    session = SessionLocal()
    try:
        _ensure_student(session, never_scanned)
        _ensure_student(session, partial)

        never_rows = _query_view_rows(session, never_scanned)
        assert len(never_rows) == 6
        assert all(row["is_present"] is False for row in never_rows)
        assert all(row["relative_path"] is None for row in never_rows)

        academic_type = session.scalar(
            select(DocumentType).where(DocumentType.code == "academic")
        )
        picture_type = session.scalar(
            select(DocumentType).where(DocumentType.code == "picture")
        )
        assert academic_type is not None
        assert picture_type is not None

        session.add(
            StudentDocument(
                student_number=partial,
                document_type_id=academic_type.id,
                relative_path="Academic/AC009902.pdf",
            )
        )
        session.add(
            StudentDocument(
                student_number=partial,
                document_type_id=picture_type.id,
                relative_path="Picture/009902.jpg",
            )
        )
        session.commit()

        partial_rows = _query_view_rows(session, partial)
        assert len(partial_rows) == 6
        present_count = sum(1 for row in partial_rows if row["is_present"])
        assert present_count == 2
        assert sum(1 for row in partial_rows if not row["is_present"]) == 4

        present_paths = {
            row["document_type_name"]: row["relative_path"]
            for row in partial_rows
            if row["is_present"]
        }
        assert present_paths["Academic"] == "Academic/AC009902.pdf"
        assert present_paths["Picture"] == "Picture/009902.jpg"
    finally:
        session.close()


@pytest.mark.integration
def test_student_checklist_paths(database_url: str | None) -> None:
    """Per-student checklist shows MISSING for absent types and relative_path for present types."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal
    from spcs.services.completeness import CompletenessService

    student_number = "009903"

    session = SessionLocal()
    try:
        _ensure_student(session, student_number, class_name="11B", year="2026")

        transcript_type = session.scalar(
            select(DocumentType).where(DocumentType.code == "transcript")
        )
        assert transcript_type is not None

        session.add(
            StudentDocument(
                student_number=student_number,
                document_type_id=transcript_type.id,
                relative_path="Transcript/TR009903.pdf",
            )
        )
        session.commit()
    finally:
        session.close()

    service = CompletenessService()
    header, rows = service.get_checklist(student_number)

    assert header.student_number == student_number
    assert header.full_name == f"Test {student_number}"
    assert header.class_name == "11B"
    assert header.year == "2026"
    assert header.score == "1/6"
    assert len(rows) == 6

    transcript_row = next(row for row in rows if row.document_type_name == "Transcript")
    assert transcript_row.status == "Present"
    assert transcript_row.path == "Transcript/TR009903.pdf"

    missing_rows = [row for row in rows if row.status == "Missing"]
    assert len(missing_rows) == 5
    assert all(row.path == "MISSING" for row in missing_rows)


def _link_all_document_types(session, student_number: str) -> None:
    """Create link rows for all six required document types when absent."""
    doc_types = session.scalars(select(DocumentType).order_by(DocumentType.sort_order)).all()
    assert len(doc_types) == 6
    existing_type_ids = set(
        session.scalars(
            select(StudentDocument.document_type_id).where(
                StudentDocument.student_number == student_number
            )
        ).all()
    )
    for doc_type in doc_types:
        if doc_type.id in existing_type_ids:
            continue
        session.add(
            StudentDocument(
                student_number=student_number,
                document_type_id=doc_type.id,
                relative_path=f"{doc_type.folder_name}/{student_number}.pdf",
            )
        )
    session.commit()


def _ensure_document_link(
    session,
    student_number: str,
    document_type_id: int,
    relative_path: str,
) -> None:
    """Insert a student document link when that type is not yet linked."""
    existing = session.scalar(
        select(StudentDocument).where(
            StudentDocument.student_number == student_number,
            StudentDocument.document_type_id == document_type_id,
        )
    )
    if existing is None:
        session.add(
            StudentDocument(
                student_number=student_number,
                document_type_id=document_type_id,
                relative_path=relative_path,
            )
        )


@pytest.mark.integration
def test_cohort_report_filters_and_sort(database_url: str | None) -> None:
    """Cohort report includes all students, filters by class, and sorts by score ascending."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal
    from spcs.services.completeness import CompletenessService

    complete_sn = "009910"
    partial_sn = "009911"
    never_sn = "009912"
    test_numbers = {complete_sn, partial_sn, never_sn}

    session = SessionLocal()
    try:
        _ensure_student(session, complete_sn, class_name="10A", year="2026")
        _ensure_student(session, partial_sn, class_name="10A", year="2026")
        _ensure_student(session, never_sn, class_name="10B", year="2026")

        _link_all_document_types(session, complete_sn)

        academic_type = session.scalar(
            select(DocumentType).where(DocumentType.code == "academic")
        )
        picture_type = session.scalar(
            select(DocumentType).where(DocumentType.code == "picture")
        )
        assert academic_type is not None
        assert picture_type is not None

        _ensure_document_link(
            session,
            partial_sn,
            academic_type.id,
            "Academic/AC009911.pdf",
        )
        _ensure_document_link(
            session,
            partial_sn,
            picture_type.id,
            "Picture/009911.jpg",
        )
        session.commit()
    finally:
        session.close()

    service = CompletenessService()

    all_rows = service.get_cohort(None, None)
    all_numbers = {row.student_number for row in all_rows}
    assert test_numbers.issubset(all_numbers)

    class_10a = service.get_cohort("10A", None)
    class_10a_numbers = {row.student_number for row in class_10a}
    assert complete_sn in class_10a_numbers
    assert partial_sn in class_10a_numbers
    assert never_sn not in class_10a_numbers

    idx_never = next(i for i, row in enumerate(all_rows) if row.student_number == never_sn)
    idx_partial = next(i for i, row in enumerate(all_rows) if row.student_number == partial_sn)
    idx_complete = next(
        i for i, row in enumerate(all_rows) if row.student_number == complete_sn
    )
    assert idx_never < idx_partial < idx_complete

    by_number = {row.student_number: row for row in all_rows if row.student_number in test_numbers}
    assert by_number[complete_sn].score == "6/6"
    assert by_number[complete_sn].status == "Complete"
    assert by_number[complete_sn].missing_types == "—"

    assert by_number[partial_sn].score == "2/6"
    assert by_number[partial_sn].status == "Incomplete"
    assert "Academic" not in by_number[partial_sn].missing_types
    assert "Picture" not in by_number[partial_sn].missing_types
    assert "ECA" in by_number[partial_sn].missing_types

    assert by_number[never_sn].score == "0/6"
    assert by_number[never_sn].status == "Incomplete"
    assert "Picture" in by_number[never_sn].missing_types
