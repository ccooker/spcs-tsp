"""Integration tests comparing REST student roster output to CompletenessService (D-09)."""

from __future__ import annotations

import re

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from spcs.api.main import app
from spcs.models.document_types import DocumentType
from spcs.models.student_documents import StudentDocument
from spcs.models.students import Student
from spcs.services.completeness import CompletenessService

client = TestClient(app)

SCORE_PATTERN = re.compile(r"^\d/6$")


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
                full_name=f"Parity {student_number}",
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


@pytest.mark.integration
def test_api_cli_roster_parity(database_url: str | None) -> None:
    """API roster JSON fields match CompletenessService.get_cohort for the same filters."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal

    partial_sn = "009926"
    class_name = "API-PARITY"
    year = "2026"

    session = SessionLocal()
    try:
        _ensure_student(session, partial_sn, class_name=class_name, year=year)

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
            "Academic/AC009926.pdf",
        )
        _ensure_document_link(
            session,
            partial_sn,
            picture_type.id,
            "Picture/009926.jpg",
        )
        session.commit()
    finally:
        session.close()

    service = CompletenessService()
    cohort_rows = service.get_cohort(class_name, year)
    assert cohort_rows

    response = client.get(
        "/api/v1/students",
        params={"class": class_name, "year": year, "limit": 200},
    )
    assert response.status_code == 200
    payload = response.json()
    assert payload["items"]

    api_item = next(item for item in payload["items"] if item["student_number"] == partial_sn)
    row = next(r for r in cohort_rows if r.student_number == partial_sn)

    assert api_item["student_number"] == row.student_number
    assert api_item["full_name"] == row.full_name
    assert api_item["class_name"] == row.class_name
    assert api_item["year"] == row.year
    assert api_item["score"] == row.score
    assert SCORE_PATTERN.match(api_item["score"])
    assert api_item["status"] == row.status
    assert api_item["status"] in ("Complete", "Incomplete")
    assert api_item["missing_types"] == row.missing_types

    first_api = payload["items"][0]
    first_row = cohort_rows[0]
    assert first_api["student_number"] == first_row.student_number
    assert first_api["score"] == first_row.score
