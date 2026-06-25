"""Student roster and checklist read endpoints (API-01, API-02)."""

from __future__ import annotations

import csv
import io
from collections.abc import Iterator
from datetime import date

from fastapi import APIRouter, Depends, HTTPException, Query
from fastapi.responses import StreamingResponse

from spcs.api.deps import StudentFilterParams, get_student_filter_params
from spcs.schemas.api.students import (
    StudentDetailResponse,
    StudentListItem,
    StudentListResponse,
    StudentRosterMeta,
)
from spcs.services.completeness import CohortRow, CompletenessService, StudentNotFoundError

router = APIRouter(prefix="/students", tags=["students"])

CSV_COLUMNS = (
    "student_number",
    "full_name",
    "class_name",
    "year",
    "score",
    "status",
    "missing_types",
)


def _sanitize_csv_cell(value: str) -> str:
    """Prefix formula-trigger characters to mitigate CSV injection in Excel."""
    if value and value[0] in ("=", "+", "-", "@"):
        return f"'{value}"
    return value


def _cohort_csv_generator(rows: list[CohortRow]) -> Iterator[str]:
    """Yield CSV header and data rows matching CLI roster column order."""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(CSV_COLUMNS)
    yield buffer.getvalue()
    buffer.seek(0)
    buffer.truncate(0)

    for row in rows:
        writer.writerow(
            [
                row.student_number,
                _sanitize_csv_cell(row.full_name or ""),
                _sanitize_csv_cell(row.class_name or ""),
                _sanitize_csv_cell(row.year or ""),
                row.score,
                row.status,
                _sanitize_csv_cell(row.missing_types),
            ]
        )
        yield buffer.getvalue()
        buffer.seek(0)
        buffer.truncate(0)


@router.get("", response_model=StudentListResponse)
def list_students(
    filters: StudentFilterParams = Depends(get_student_filter_params),
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
) -> StudentListResponse:
    """Return paginated cohort roster sorted lowest-score-first."""
    rows = CompletenessService().get_cohort(
        filters.class_name,
        filters.year,
        q=filters.q,
        status=filters.status,
    )
    page = rows[offset : offset + limit]
    return StudentListResponse(
        items=[StudentListItem.from_cohort_row(row) for row in page],
        total=len(rows),
        limit=limit,
        offset=offset,
    )


@router.get("/meta", response_model=StudentRosterMeta)
def student_roster_meta() -> StudentRosterMeta:
    """Return distinct class and year values for filter dropdowns."""
    meta = CompletenessService().get_roster_meta()
    return StudentRosterMeta.from_service(meta)


@router.get("/export.csv")
def export_students_csv(
    filters: StudentFilterParams = Depends(get_student_filter_params),
) -> StreamingResponse:
    """Stream CSV cohort report matching CLI columns and active filters."""
    rows = CompletenessService().get_cohort(
        filters.class_name,
        filters.year,
        q=filters.q,
        status=filters.status,
    )
    filename = f"cohort-report-{date.today().isoformat()}.csv"
    return StreamingResponse(
        _cohort_csv_generator(rows),
        media_type="text/csv",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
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
