"""Read-only completeness reporting from completeness_status view."""

from __future__ import annotations

from dataclasses import dataclass

from sqlalchemy import text

from spcs.db.session import SessionLocal
from spcs.services.student_number import normalize_student_number


class StudentNotFoundError(LookupError):
    """Raised when a report targets a student number not in the roster."""

    def __init__(self, student_number: str) -> None:
        self.student_number = student_number
        super().__init__(f"Student {student_number} not found")


@dataclass
class StudentHeader:
    """Student identity fields shown above the checklist table."""

    student_number: str
    full_name: str | None
    class_name: str | None
    year: str | None
    score: str


@dataclass
class ChecklistRow:
    """One document type row in a per-student checklist."""

    document_type_name: str
    status: str
    path: str


@dataclass
class CohortRow:
    """One student row in a flat cohort completeness report."""

    student_number: str
    full_name: str | None
    class_name: str | None
    year: str | None
    score: str
    status: str
    missing_types: str


COHORT_SQL = """
WITH student_scores AS (
    SELECT
        cs.student_number,
        SUM(CASE WHEN cs.is_present THEN 1 ELSE 0 END) AS present_count,
        string_agg(
            cs.document_type_name,
            ', ' ORDER BY cs.sort_order
        ) FILTER (WHERE NOT cs.is_present) AS missing_types
    FROM completeness_status cs
    GROUP BY cs.student_number
)
SELECT
    s.student_number,
    s.full_name,
    s.class_name,
    s.year,
    ss.present_count || '/6' AS score,
    CASE WHEN ss.present_count = 6 THEN 'Complete' ELSE 'Incomplete' END AS status,
    COALESCE(ss.missing_types, '') AS missing_types_raw
FROM students s
JOIN student_scores ss ON ss.student_number = s.student_number
WHERE (CAST(:class_name AS VARCHAR) IS NULL OR s.class_name = :class_name)
  AND (CAST(:year AS VARCHAR) IS NULL OR s.year = :year)
ORDER BY ss.present_count ASC, s.student_number ASC
"""


class CompletenessService:
    """Query completeness_status for per-student document checklists."""

    def get_checklist(self, raw_number: str) -> tuple[StudentHeader, list[ChecklistRow]]:
        """Return student header and six-row checklist ordered by document type sort_order."""
        student_number = normalize_student_number(raw_number)
        session = SessionLocal()
        try:
            return self._get_checklist(session, student_number)
        finally:
            session.close()

    def _get_checklist(
        self, session, student_number: str
    ) -> tuple[StudentHeader, list[ChecklistRow]]:
        student_row = session.execute(
            text(
                """
                SELECT student_number, full_name, class_name, year
                FROM students
                WHERE student_number = :sn
                """
            ),
            {"sn": student_number},
        ).mappings().first()

        if student_row is None:
            raise StudentNotFoundError(student_number)

        checklist_rows = session.execute(
            text(
                """
                SELECT document_type_name, is_present, relative_path, sort_order
                FROM completeness_status
                WHERE student_number = :sn
                ORDER BY sort_order
                """
            ),
            {"sn": student_number},
        ).mappings().all()

        present_count = sum(1 for row in checklist_rows if row["is_present"])
        header = StudentHeader(
            student_number=student_row["student_number"],
            full_name=student_row["full_name"],
            class_name=student_row["class_name"],
            year=student_row["year"],
            score=f"{present_count}/6",
        )

        rows = [
            ChecklistRow(
                document_type_name=row["document_type_name"],
                status="Present" if row["is_present"] else "Missing",
                path=row["relative_path"] if row["is_present"] else "MISSING",
            )
            for row in checklist_rows
        ]
        return header, rows

    def get_cohort(
        self,
        class_name: str | None,
        year: str | None,
    ) -> list[CohortRow]:
        """Return flat cohort roster sorted by lowest completeness score first."""
        session = SessionLocal()
        try:
            return self._get_cohort(session, class_name, year)
        finally:
            session.close()

    def _get_cohort(
        self,
        session,
        class_name: str | None,
        year: str | None,
    ) -> list[CohortRow]:
        rows = session.execute(
            text(COHORT_SQL),
            {"class_name": class_name, "year": year},
        ).mappings().all()

        return [
            CohortRow(
                student_number=row["student_number"],
                full_name=row["full_name"],
                class_name=row["class_name"],
                year=row["year"],
                score=row["score"],
                status=row["status"],
                missing_types=row["missing_types_raw"] or "—",
            )
            for row in rows
        ]
