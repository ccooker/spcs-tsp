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
    doc_picture: bool = False
    doc_academic: bool = False
    doc_eca: bool = False
    doc_reference: bool = False
    doc_testimonial: bool = False
    doc_transcript: bool = False


@dataclass
class RosterMeta:
    """Distinct class and year values for roster filter dropdowns."""

    class_names: list[str]
    years: list[str]


COHORT_SQL = """
WITH student_scores AS (
    SELECT
        cs.student_number,
        SUM(CASE WHEN cs.is_present THEN 1 ELSE 0 END) AS present_count,
        MAX(CASE WHEN cs.sort_order = 1 THEN (CASE WHEN cs.is_present THEN 1 ELSE 0 END) END) AS doc_picture,
        MAX(CASE WHEN cs.sort_order = 2 THEN (CASE WHEN cs.is_present THEN 1 ELSE 0 END) END) AS doc_academic,
        MAX(CASE WHEN cs.sort_order = 3 THEN (CASE WHEN cs.is_present THEN 1 ELSE 0 END) END) AS doc_eca,
        MAX(CASE WHEN cs.sort_order = 4 THEN (CASE WHEN cs.is_present THEN 1 ELSE 0 END) END) AS doc_reference,
        MAX(CASE WHEN cs.sort_order = 5 THEN (CASE WHEN cs.is_present THEN 1 ELSE 0 END) END) AS doc_testimonial,
        MAX(CASE WHEN cs.sort_order = 6 THEN (CASE WHEN cs.is_present THEN 1 ELSE 0 END) END) AS doc_transcript,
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
    COALESCE(ss.missing_types, '') AS missing_types_raw,
    ss.doc_picture,
    ss.doc_academic,
    ss.doc_eca,
    ss.doc_reference,
    ss.doc_testimonial,
    ss.doc_transcript
FROM students s
JOIN student_scores ss ON ss.student_number = s.student_number
WHERE (CAST(:class_name AS VARCHAR) IS NULL OR s.class_name = :class_name)
  AND (CAST(:year AS VARCHAR) IS NULL OR s.year = :year)
  AND (
      CAST(:q AS VARCHAR) IS NULL OR :q = ''
      OR s.student_number ILIKE '%' || :q || '%'
      OR s.full_name ILIKE '%' || :q || '%'
  )
  AND (
      CAST(:status AS VARCHAR) IS NULL OR :status = ''
      OR (:status = 'complete' AND ss.present_count = 6)
      OR (:status = 'incomplete' AND ss.present_count < 6)
  )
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
        *,
        q: str | None = None,
        status: str | None = None,
    ) -> list[CohortRow]:
        """Return flat cohort roster sorted by lowest completeness score first."""
        session = SessionLocal()
        try:
            return self._get_cohort(session, class_name, year, q=q, status=status)
        finally:
            session.close()

    def _get_cohort(
        self,
        session,
        class_name: str | None,
        year: str | None,
        *,
        q: str | None = None,
        status: str | None = None,
    ) -> list[CohortRow]:
        rows = session.execute(
            text(COHORT_SQL),
            {
                "class_name": class_name,
                "year": year,
                "q": q,
                "status": status,
            },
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
                doc_picture=bool(row["doc_picture"]),
                doc_academic=bool(row["doc_academic"]),
                doc_eca=bool(row["doc_eca"]),
                doc_reference=bool(row["doc_reference"]),
                doc_testimonial=bool(row["doc_testimonial"]),
                doc_transcript=bool(row["doc_transcript"]),
            )
            for row in rows
        ]

    def get_roster_meta(self) -> RosterMeta:
        """Return distinct class_name and year values for filter dropdowns."""
        session = SessionLocal()
        try:
            class_names = session.execute(
                text(
                    """
                    SELECT DISTINCT class_name
                    FROM students
                    WHERE class_name IS NOT NULL
                    ORDER BY class_name
                    """
                )
            ).scalars().all()
            years = session.execute(
                text(
                    """
                    SELECT DISTINCT year
                    FROM students
                    WHERE year IS NOT NULL
                    ORDER BY year
                    """
                )
            ).scalars().all()
            return RosterMeta(class_names=list(class_names), years=list(years))
        finally:
            session.close()
