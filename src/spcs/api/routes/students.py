"""Student roster and checklist read endpoints (API-01, API-02)."""

from __future__ import annotations

from fastapi import APIRouter, HTTPException, Query

from spcs.schemas.api.students import (
    StudentDetailResponse,
    StudentListItem,
    StudentListResponse,
)
from spcs.services.completeness import CompletenessService, StudentNotFoundError

router = APIRouter(prefix="/students", tags=["students"])


@router.get("", response_model=StudentListResponse)
def list_students(
    class_name: str | None = Query(None, alias="class"),
    year: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> StudentListResponse:
    """Return paginated cohort roster sorted lowest-score-first."""
    rows = CompletenessService().get_cohort(class_name, year)
    page = rows[offset : offset + limit]
    return StudentListResponse(
        items=[StudentListItem.from_cohort_row(row) for row in page],
        total=len(rows),
        limit=limit,
        offset=offset,
    )


@router.get("/{student_number}", response_model=StudentDetailResponse)
def get_student(student_number: str) -> StudentDetailResponse:
    """Return six-row document checklist for one student."""
    try:
        header, checklist = CompletenessService().get_checklist(student_number)
    except StudentNotFoundError:
        raise HTTPException(status_code=404, detail="Student not found") from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
    return StudentDetailResponse.from_service(header, checklist)
