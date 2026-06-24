"""Pydantic DTOs for student roster and checklist API responses."""

from __future__ import annotations

from pydantic import BaseModel

from spcs.services.completeness import ChecklistRow, CohortRow, StudentHeader


class StudentListItem(BaseModel):
    """One student row in a paginated cohort roster."""

    student_number: str
    full_name: str | None
    class_name: str | None
    year: str | None
    score: str
    status: str
    missing_types: str

    @classmethod
    def from_cohort_row(cls, row: CohortRow) -> StudentListItem:
        return cls(
            student_number=row.student_number,
            full_name=row.full_name,
            class_name=row.class_name,
            year=row.year,
            score=row.score,
            status=row.status,
            missing_types=row.missing_types,
        )


class StudentListResponse(BaseModel):
    """Paginated cohort roster wrapper."""

    items: list[StudentListItem]
    total: int
    limit: int
    offset: int


class ChecklistItem(BaseModel):
    """One document type row in a per-student checklist."""

    document_type_name: str
    status: str
    path: str


class StudentDetailResponse(BaseModel):
    """Student header plus six-row document checklist."""

    student_number: str
    full_name: str | None
    class_name: str | None
    year: str | None
    score: str
    checklist: list[ChecklistItem]

    @classmethod
    def from_service(
        cls,
        header: StudentHeader,
        rows: list[ChecklistRow],
    ) -> StudentDetailResponse:
        return cls(
            student_number=header.student_number,
            full_name=header.full_name,
            class_name=header.class_name,
            year=header.year,
            score=header.score,
            checklist=[
                ChecklistItem(
                    document_type_name=row.document_type_name,
                    status=row.status,
                    path=row.path,
                )
                for row in rows
            ],
        )
