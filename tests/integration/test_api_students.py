"""Integration tests for student roster and checklist REST endpoints (API-01, API-02)."""

from __future__ import annotations

import csv
import io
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

    response = client.get("/api/v1/students/009999")
    assert response.status_code == 404
    assert response.json()["detail"] == "Student not found"


DOC_KEYS = ("picture", "academic", "eca", "reference", "testimonial", "transcript")


@pytest.mark.integration
def test_roster_q_filter(database_url: str | None) -> None:
    """Roster q param filters by partial student_number and partial full_name."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal

    sn_a = "009930"
    sn_b = "009931"

    session = SessionLocal()
    try:
        _ensure_student(session, sn_a, class_name="API-Q-A", year="2026")
        _ensure_student(session, sn_b, class_name="API-Q-B", year="2026")
        student_a = session.get(Student, sn_a)
        assert student_a is not None
        student_a.full_name = "UniqueAlpha Searchable"
        session.commit()
    finally:
        session.close()

    by_number = client.get("/api/v1/students", params={"q": "9930", "limit": 200})
    assert by_number.status_code == 200
    numbers = {item["student_number"] for item in by_number.json()["items"]}
    assert sn_a in numbers
    assert sn_b not in numbers

    by_name = client.get("/api/v1/students", params={"q": "UniqueAlpha", "limit": 200})
    assert by_name.status_code == 200
    numbers = {item["student_number"] for item in by_name.json()["items"]}
    assert sn_a in numbers
    assert sn_b not in numbers


@pytest.mark.integration
def test_roster_status_filter(database_url: str | None) -> None:
    """status=complete and status=incomplete filter roster by present_count."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal

    complete_sn = "009932"
    incomplete_sn = "009933"

    session = SessionLocal()
    try:
        _ensure_student(session, complete_sn, class_name="API-STAT", year="2026")
        _ensure_student(session, incomplete_sn, class_name="API-STAT", year="2026")
        _link_all_document_types(session, complete_sn)
        session.commit()
    finally:
        session.close()

    complete_resp = client.get(
        "/api/v1/students",
        params={"class": "API-STAT", "status": "complete", "limit": 200},
    )
    assert complete_resp.status_code == 200
    complete_items = complete_resp.json()["items"]
    complete_numbers = {item["student_number"] for item in complete_items}
    assert complete_sn in complete_numbers
    assert incomplete_sn not in complete_numbers
    assert all(_score_value(item["score"]) == 6 for item in complete_items)

    incomplete_resp = client.get(
        "/api/v1/students",
        params={"class": "API-STAT", "status": "incomplete", "limit": 200},
    )
    assert incomplete_resp.status_code == 200
    incomplete_items = incomplete_resp.json()["items"]
    incomplete_numbers = {item["student_number"] for item in incomplete_items}
    assert incomplete_sn in incomplete_numbers
    assert complete_sn not in incomplete_numbers
    assert all(_score_value(item["score"]) < 6 for item in incomplete_items)


@pytest.mark.integration
def test_roster_document_presence(database_url: str | None) -> None:
    """Roster items include documents object with six boolean keys."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal

    student_number = "009934"

    session = SessionLocal()
    try:
        _ensure_student(session, student_number, class_name="API-DOC", year="2026")

        picture_type = session.scalar(
            select(DocumentType).where(DocumentType.code == "picture")
        )
        academic_type = session.scalar(
            select(DocumentType).where(DocumentType.code == "academic")
        )
        assert picture_type is not None
        assert academic_type is not None

        _ensure_document_link(
            session,
            student_number,
            picture_type.id,
            "Picture/009934.jpg",
        )
        session.commit()
    finally:
        session.close()

    response = client.get(
        "/api/v1/students",
        params={"class": "API-DOC", "limit": 200},
    )
    assert response.status_code == 200
    item = next(
        row for row in response.json()["items"] if row["student_number"] == student_number
    )
    documents = item["documents"]
    assert set(documents.keys()) == set(DOC_KEYS)
    assert documents["picture"] is True
    assert documents["academic"] is False
    assert documents["eca"] is False
    assert documents["reference"] is False
    assert documents["testimonial"] is False
    assert documents["transcript"] is False


@pytest.mark.integration
def test_roster_combined_filters(database_url: str | None) -> None:
    """Combined q, class, and status filters preserve lowest-score-first order."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal

    never_sn = "009935"
    partial_sn = "009936"
    complete_sn = "009937"

    session = SessionLocal()
    try:
        for sn in (never_sn, partial_sn, complete_sn):
            _ensure_student(session, sn, class_name="API-COMB", year="2026")
            student = session.get(Student, sn)
            assert student is not None
            student.full_name = f"CombinedFilter {sn}"

        academic_type = session.scalar(
            select(DocumentType).where(DocumentType.code == "academic")
        )
        assert academic_type is not None
        _ensure_document_link(
            session,
            partial_sn,
            academic_type.id,
            "Academic/AC009936.pdf",
        )
        _link_all_document_types(session, complete_sn)
        session.commit()
    finally:
        session.close()

    response = client.get(
        "/api/v1/students",
        params={
            "q": "CombinedFilter",
            "class": "API-COMB",
            "year": "2026",
            "status": "incomplete",
            "limit": 200,
        },
    )
    assert response.status_code == 200
    items = response.json()["items"]
    test_items = [item for item in items if item["student_number"] in {never_sn, partial_sn}]
    assert len(test_items) == 2
    scores = [_score_value(item["score"]) for item in test_items]
    assert scores == sorted(scores)
    assert scores[0] == 0
    assert scores[1] == 1


@pytest.mark.integration
def test_roster_meta(database_url: str | None) -> None:
    """GET /api/v1/students/meta returns distinct class_names and years."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal

    session = SessionLocal()
    try:
        _ensure_student(session, "009938", class_name="API-META-A", year="2025")
        _ensure_student(session, "009939", class_name="API-META-B", year="2027")
        session.commit()
    finally:
        session.close()

    response = client.get("/api/v1/students/meta")
    assert response.status_code == 200
    data = response.json()
    assert "class_names" in data
    assert "years" in data
    assert "API-META-A" in data["class_names"]
    assert "API-META-B" in data["class_names"]
    assert "2025" in data["years"]
    assert "2027" in data["years"]


@pytest.mark.integration
def test_meta_route_not_shadowed(database_url: str | None) -> None:
    """GET /api/v1/students/meta returns JSON meta, not student detail 404."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    response = client.get("/api/v1/students/meta")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("application/json")
    data = response.json()
    assert "class_names" in data
    assert "years" in data
    assert data.get("detail") != "Student not found"


@pytest.mark.integration
def test_export_csv_columns(database_url: str | None) -> None:
    """export.csv returns CSV with CLI roster column order and attachment header."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    response = client.get("/api/v1/students/export.csv", params={"limit": 1})
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert "attachment" in response.headers.get("content-disposition", "").lower()

    reader = csv.reader(io.StringIO(response.text))
    header = next(reader)
    assert header == [
        "student_number",
        "full_name",
        "class_name",
        "year",
        "score",
        "status",
        "missing_types",
    ]


@pytest.mark.integration
def test_export_csv_filtered(database_url: str | None) -> None:
    """export.csv row count matches list endpoint total for the same class filter."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal

    session = SessionLocal()
    try:
        _ensure_student(session, "009940", class_name="API-EXP-A", year="2026")
        _ensure_student(session, "009941", class_name="API-EXP-B", year="2026")
        session.commit()
    finally:
        session.close()

    list_resp = client.get(
        "/api/v1/students",
        params={"class": "API-EXP-A", "limit": 200},
    )
    assert list_resp.status_code == 200
    list_total = list_resp.json()["total"]

    export_resp = client.get("/api/v1/students/export.csv", params={"class": "API-EXP-A"})
    assert export_resp.status_code == 200
    reader = csv.reader(io.StringIO(export_resp.text))
    next(reader)  # skip header
    export_rows = list(reader)
    assert len(export_rows) == list_total


@pytest.mark.integration
def test_export_route_not_shadowed(database_url: str | None) -> None:
    """GET /api/v1/students/export.csv returns CSV body, not detail JSON 404."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    response = client.get("/api/v1/students/export.csv")
    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/csv")
    assert not response.text.strip().startswith("{")
    assert "Student not found" not in response.text
