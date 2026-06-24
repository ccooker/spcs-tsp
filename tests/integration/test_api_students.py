"""Integration tests for student roster and checklist REST endpoints (API-01, API-02)."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from spcs.api.main import app
from spcs.models.document_types import DocumentType
from spcs.models.student_documents import StudentDocument
from spcs.models.students import Student

client = TestClient(app)

SCORE_PATTERN = re.compile(r"^\d/6$")


def _score_value(score: str) -> int:
    return int(score.split("/")[0])


def _ensure_student(
    session,
    student_number: str,
    *,
    class_name: str | None = None,
    year: str | None = None,
) -> None:
    existing = session.get(Student, student_number)
    if existing is None:
        session.add(
            Student(
                student_number=student_number,
                full_name=f"API Test {student_number}",
                class_name=class_name,
                year=year,
            )
        )
        session.commit()


def _ensure_document_link(
    session,
    student_number: str,
    document_type_id: int,
    relative_path: str,
) -> None:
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


def _link_all_document_types(session, student_number: str) -> None:
    doc_types = session.scalars(select(DocumentType).order_by(DocumentType.sort_order)).all()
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


@pytest.mark.integration
def test_roster_pagination(database_url: str | None) -> None:
    """Paginated roster returns total, respects limit, and preserves lowest-score-first order."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal

    never_sn = "009920"
    partial_sn = "009921"
    complete_sn = "009922"

    session = SessionLocal()
    try:
        _ensure_student(session, never_sn, class_name="API-PAG", year="2026")
        _ensure_student(session, partial_sn, class_name="API-PAG", year="2026")
        _ensure_student(session, complete_sn, class_name="API-PAG", year="2026")

        academic_type = session.scalar(
            select(DocumentType).where(DocumentType.code == "academic")
        )
        assert academic_type is not None

        _ensure_document_link(
            session,
            partial_sn,
            academic_type.id,
            "Academic/AC009921.pdf",
        )
        _link_all_document_types(session, complete_sn)
        session.commit()
    finally:
        session.close()

    limit = 2
    page1 = client.get(
        "/api/v1/students",
        params={"class": "API-PAG", "year": "2026", "limit": limit, "offset": 0},
    )
    assert page1.status_code == 200
    data1 = page1.json()
    assert data1["total"] >= limit
    assert len(data1["items"]) <= limit
    assert data1["limit"] == limit
    assert data1["offset"] == 0

    page2 = client.get(
        "/api/v1/students",
        params={"class": "API-PAG", "year": "2026", "limit": limit, "offset": limit},
    )
    assert page2.status_code == 200
    data2 = page2.json()
    assert data2["total"] == data1["total"]
    assert len(data2["items"]) <= limit

    combined_scores = [_score_value(item["score"]) for item in data1["items"] + data2["items"]]
    test_scores = {
        item["student_number"]: _score_value(item["score"])
        for item in data1["items"] + data2["items"]
        if item["student_number"] in {never_sn, partial_sn, complete_sn}
    }
    assert test_scores[never_sn] == 0
    assert test_scores[partial_sn] == 1
    assert test_scores[complete_sn] == 6
    assert combined_scores == sorted(combined_scores)


@pytest.mark.integration
def test_roster_class_year_filter(database_url: str | None) -> None:
    """Class and year query params reduce the roster versus an unfiltered request."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal

    class_a_sn = "009923"
    class_b_sn = "009924"

    session = SessionLocal()
    try:
        _ensure_student(session, class_a_sn, class_name="API-FIL-A", year="2026")
        _ensure_student(session, class_b_sn, class_name="API-FIL-B", year="2027")
        session.commit()
    finally:
        session.close()

    unfiltered = client.get("/api/v1/students", params={"limit": 200})
    assert unfiltered.status_code == 200
    unfiltered_total = unfiltered.json()["total"]

    class_filtered = client.get("/api/v1/students", params={"class": "API-FIL-A", "limit": 200})
    assert class_filtered.status_code == 200
    class_data = class_filtered.json()
    assert class_data["total"] <= unfiltered_total
    assert any(item["student_number"] == class_a_sn for item in class_data["items"])
    assert all(item["class_name"] == "API-FIL-A" for item in class_data["items"])

    year_filtered = client.get(
        "/api/v1/students",
        params={"class": "API-FIL-B", "year": "2027", "limit": 200},
    )
    assert year_filtered.status_code == 200
    year_data = year_filtered.json()
    assert year_data["total"] < class_data["total"] or year_data["total"] <= unfiltered_total
    assert any(item["student_number"] == class_b_sn for item in year_data["items"])
    assert all(item["year"] == "2027" for item in year_data["items"])


@pytest.mark.integration
def test_student_detail_six_rows(database_url: str | None) -> None:
    """Detail endpoint returns six checklist rows with Present/Missing and path or MISSING."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal

    student_number = "009925"

    session = SessionLocal()
    try:
        _ensure_student(session, student_number, class_name="11B", year="2026")

        transcript_type = session.scalar(
            select(DocumentType).where(DocumentType.code == "transcript")
        )
        assert transcript_type is not None

        _ensure_document_link(
            session,
            student_number,
            transcript_type.id,
            "Transcript/TR009925.pdf",
        )
        session.commit()
    finally:
        session.close()

    response = client.get(f"/api/v1/students/{student_number}")
    assert response.status_code == 200
    data = response.json()

    assert data["student_number"] == student_number
    assert data["score"] == "1/6"
    assert SCORE_PATTERN.match(data["score"])
    assert len(data["checklist"]) == 6

    for item in data["checklist"]:
        assert item["status"] in ("Present", "Missing")
        if item["status"] == "Present":
            assert item["path"] != "MISSING"
        else:
            assert item["path"] == "MISSING"

    transcript = next(row for row in data["checklist"] if row["document_type_name"] == "Transcript")
    assert transcript["status"] == "Present"
    assert transcript["path"] == "Transcript/TR009925.pdf"


@pytest.mark.integration
def test_student_not_found(database_url: str | None) -> None:
    """Unknown student number returns 404."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    response = client.get("/api/v1/students/009999999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Student not found"
