"""Student CSV import orchestration: header gate, staging, validation, upsert."""

from __future__ import annotations

import csv
import logging
from collections import defaultdict
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from pydantic import ValidationError
from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from spcs.config.settings import Settings
from spcs.db.session import SessionLocal
from spcs.models.document_types import DocumentType
from spcs.models.import_errors import ImportError as ImportErrorRow
from spcs.models.import_runs import ImportRun
from spcs.models.students import Student
from spcs.models.students_staging import StudentsStaging
from spcs.schemas.student_csv import CANONICAL_HEADERS, StudentCsvRow
from spcs.services.audit import log_event
from spcs.services.filename_matcher import student_has_matching_file

logger = logging.getLogger(__name__)


class HeaderMismatchError(Exception):
    """Raised when CSV headers do not match the canonical template."""

    def __init__(self, expected: list[str], actual: list[str]) -> None:
        self.expected = expected
        self.actual = actual
        super().__init__(f"header mismatch: expected {expected}, got {actual}")


@dataclass
class ImportResult:
    """Outcome of a student CSV import run."""

    import_id: int
    source_filename: str
    accepted: int = 0
    created: int = 0
    updated: int = 0
    rejected: int = 0
    errors: list[tuple[int, str]] = field(default_factory=list)
    header_error: bool = False
    expected_headers: list[str] = field(default_factory=list)
    actual_headers: list[str] = field(default_factory=list)
    missing_file_count: int = 0


class StudentImportService:
    """Orchestrates CSV read, staging, validation, and production upsert."""

    def run(self, path: Path) -> ImportResult:
        """Import students from a CSV file path (CLI backward-compatible wrapper)."""
        run_id = self.begin_import_run(path)
        return self.execute_import(run_id, path)

    def begin_import_run(self, path: Path) -> int:
        """Create import_runs row with status running; return ID before CSV work."""
        session = SessionLocal()
        try:
            import_run = ImportRun(
                started_at=datetime.now(UTC),
                source_filename=path.name,
                status="running",
            )
            session.add(import_run)
            session.flush()
            import_id = import_run.id
            session.commit()
            return import_id
        finally:
            session.close()

    def execute_import(self, run_id: int, path: Path) -> ImportResult:
        """Run CSV import for an existing import_runs row."""
        session = SessionLocal()
        try:
            import_run = session.get(ImportRun, run_id)
            if import_run is None:
                raise ValueError(f"import run {run_id} not found")
            try:
                return self._execute_import(session, import_run, path)
            except Exception:
                session.rollback()
                import_run = session.get(ImportRun, run_id)
                if import_run is not None and import_run.status == "running":
                    import_run.status = "failed"
                    import_run.completed_at = datetime.now(UTC)
                    session.commit()
                raise
        finally:
            session.close()

    def _execute_import(self, session, import_run: ImportRun, path: Path) -> ImportResult:
        source_filename = path.name
        raw_rows, header_mismatch = self._read_csv(path)
        import_id = import_run.id

        import_run.total_rows = len(raw_rows)
        session.flush()

        logger.info("import started import_id=%s file=%s", import_id, source_filename)
        session.commit()
        _log_import_event(
            "import.started",
            {
                "import_id": import_id,
                "source_filename": source_filename,
                "total_rows": len(raw_rows),
            },
        )

        if header_mismatch is not None:
            expected, actual, header_message = header_mismatch
            import_run.status = "failed"
            import_run.completed_at = datetime.now(UTC)
            import_run.error_count = 1
            import_run.success_count = 0
            session.add(
                ImportErrorRow(
                    import_id=import_id,
                    row_no=1,
                    error_message=header_message,
                )
            )
            session.commit()
            _log_import_event(
                "import.failed",
                {
                    "import_id": import_id,
                    "source_filename": source_filename,
                    "rejected": 1,
                    "error_count": 1,
                    "header_mismatch": True,
                },
            )
            return ImportResult(
                import_id=import_id,
                source_filename=source_filename,
                rejected=1,
                errors=[(1, header_message)],
                header_error=True,
                expected_headers=expected,
                actual_headers=actual,
            )

        for row_no, raw in enumerate(raw_rows, start=2):
            session.add(
                StudentsStaging(
                    import_id=import_id,
                    row_no=row_no,
                    student_number=raw.get("student_number") or None,
                    full_name=raw.get("full_name") or None,
                    class_name=raw.get("class_name") or None,
                    year=raw.get("year") or None,
                    date_of_birth=_parse_optional_date(raw.get("date_of_birth")),
                    gender=raw.get("gender") or None,
                    contact=raw.get("contact") or None,
                    enrollment_date=_parse_optional_date(raw.get("enrollment_date")),
                )
            )

        validated: list[StudentCsvRow] = []
        valid_by_row: dict[int, StudentCsvRow] = {}
        errors: list[tuple[int, str]] = []

        for row_no, raw in enumerate(raw_rows, start=2):
            try:
                row = StudentCsvRow.model_validate(raw)
                validated.append(row)
                valid_by_row[row_no] = row
            except ValidationError as exc:
                message = "; ".join(
                    f"{'.'.join(str(p) for p in err['loc'])}: {err['msg']}"
                    for err in exc.errors()
                )
                errors.append((row_no, message))
                session.add(
                    ImportErrorRow(
                        import_id=import_id,
                        row_no=row_no,
                        error_message=message,
                    )
                )
                logger.info(
                    "import row rejected import_id=%s row_no=%s student_number=%s",
                    import_id,
                    row_no,
                    raw.get("student_number", ""),
                )

        duplicate_errors = self._detect_duplicate_errors(valid_by_row)
        for row_no, message in duplicate_errors:
            errors.append((row_no, message))
            session.add(
                ImportErrorRow(
                    import_id=import_id,
                    row_no=row_no,
                    error_message=message,
                )
            )
            logger.info(
                "import duplicate rejected import_id=%s row_no=%s",
                import_id,
                row_no,
            )

        if errors:
            import_run.status = "failed"
            import_run.completed_at = datetime.now(UTC)
            import_run.error_count = len(errors)
            import_run.success_count = 0
            session.commit()
            _log_import_event(
                "import.failed",
                {
                    "import_id": import_id,
                    "source_filename": source_filename,
                    "rejected": len(errors),
                    "error_count": len(errors),
                    "header_mismatch": False,
                },
            )
            return ImportResult(
                import_id=import_id,
                source_filename=source_filename,
                rejected=len(errors),
                errors=errors,
            )

        student_numbers = [row.student_number for row in validated]
        existing = set(
            session.scalars(
                select(Student.student_number).where(
                    Student.student_number.in_(student_numbers)
                )
            ).all()
        )

        upsert_rows = [
            {
                "student_number": row.student_number,
                "full_name": row.full_name,
                "class_name": row.class_name,
                "year": row.year,
                "date_of_birth": row.date_of_birth,
                "gender": row.gender,
                "contact": row.contact,
                "enrollment_date": row.enrollment_date,
            }
            for row in validated
        ]

        stmt = insert(Student).values(upsert_rows)
        update_cols = {
            c.name: func.coalesce(
                getattr(stmt.excluded, c.name), getattr(Student, c.name)
            )
            for c in Student.__table__.columns
            if c.name not in ("student_number", "created_at")
        }
        update_cols["updated_at"] = func.now()
        session.execute(
            stmt.on_conflict_do_update(
                index_elements=[Student.student_number],
                set_=update_cols,
            )
        )

        accepted = len(validated)
        updated = len(existing)
        created = accepted - updated

        import_run.status = "completed"
        import_run.completed_at = datetime.now(UTC)
        import_run.success_count = accepted
        import_run.error_count = 0
        session.commit()

        logger.info(
            "import completed import_id=%s accepted=%s created=%s updated=%s",
            import_id,
            accepted,
            created,
            updated,
        )

        _log_import_event(
            "import.completed",
            {
                "import_id": import_id,
                "source_filename": source_filename,
                "accepted": accepted,
                "created": created,
                "updated": updated,
                "rejected": 0,
            },
        )

        missing_file_count = count_students_without_files(
            _resolve_data_root(), student_numbers
        )

        return ImportResult(
            import_id=import_id,
            source_filename=source_filename,
            accepted=accepted,
            created=created,
            updated=updated,
            rejected=0,
            missing_file_count=missing_file_count,
        )

    def _read_csv(
        self, path: Path
    ) -> tuple[list[dict[str, str]], tuple[list[str], list[str], str] | None]:
        """Read CSV rows; return header mismatch details when headers differ."""
        with path.open(encoding="utf-8-sig", newline="") as handle:
            reader = csv.DictReader(handle)
            headers = list(reader.fieldnames or [])
            if headers != CANONICAL_HEADERS:
                expected = ", ".join(CANONICAL_HEADERS)
                actual = ", ".join(headers)
                message = f"expected headers [{expected}], got [{actual}]"
                return [], (CANONICAL_HEADERS, headers, message)
            rows = [{k: (v or "") for k, v in row.items()} for row in reader]
        return rows, None

    @staticmethod
    def _detect_duplicate_errors(
        valid_by_row: dict[int, StudentCsvRow],
    ) -> list[tuple[int, str]]:
        """Flag every row sharing a normalized student_number per D-13."""
        by_number: dict[str, list[int]] = defaultdict(list)
        for row_no, row in valid_by_row.items():
            by_number[row.student_number].append(row_no)

        errors: list[tuple[int, str]] = []
        for student_number, row_nos in by_number.items():
            if len(row_nos) <= 1:
                continue
            conflict_list = ", ".join(str(r) for r in sorted(row_nos))
            message = (
                f"duplicate student_number {student_number} "
                f"conflicts with rows {conflict_list}"
            )
            for row_no in row_nos:
                errors.append((row_no, message))
        return errors


def count_students_without_files(data_root: Path | None, student_numbers: list[str]) -> int:
    """Count imported students with no matching file in any document folder (D-08)."""
    if data_root is None or not data_root.is_dir():
        if data_root is not None:
            logger.warning("file sanity check skipped: DATA_ROOT is not a directory: %s", data_root)
        else:
            logger.warning("file sanity check skipped: DATA_ROOT unavailable")
        return 0

    session = SessionLocal()
    try:
        document_types = list(session.scalars(select(DocumentType)).all())
    finally:
        session.close()

    missing = 0
    for student_number in student_numbers:
        if not student_has_matching_file(data_root, student_number, document_types):
            missing += 1
    return missing


def _resolve_data_root() -> Path | None:
    """Load DATA_ROOT from settings; return None when unavailable."""
    try:
        return Settings().data_root
    except Exception as exc:
        logger.warning("file sanity check skipped: could not load settings: %s", exc)
        return None


def _log_import_event(event_type: str, details: dict) -> None:
    """Write import lifecycle event after main transaction commit (Pitfall 6)."""
    audit_session = SessionLocal()
    try:
        log_event(audit_session, event_type, details, actor="system")
    finally:
        audit_session.close()


def _parse_optional_date(value: str | None):
    """Parse ISO date string for staging raw columns; invalid values stay None."""
    if not value or not value.strip():
        return None
    from datetime import date

    try:
        return date.fromisoformat(value.strip())
    except ValueError:
        return None
