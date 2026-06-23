# Phase 3: File Discovery & Linking - Pattern Map

**Mapped:** 2026-06-22
**Files analyzed:** 14 (new/modified)
**Analogs found:** 13 / 14

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/spcs/services/document_scan.py` | service | batch + CRUD | `src/spcs/services/student_import.py` | exact |
| `src/spcs/services/filename_matcher.py` | utility | transform | `src/spcs/services/student_import.py` (`_student_has_matching_file`) | partial |
| `src/spcs/models/scan_orphans.py` | model | CRUD | `src/spcs/models/import_errors.py` | role-match |
| `alembic/versions/003_scan_orphans.py` | migration | batch | `alembic/versions/001_initial_schema.py` | role-match |
| `src/spcs/cli.py` | route | request-response | `src/spcs/cli.py` (import subcommand) | exact |
| `src/spcs/services/student_import.py` | service | transform | `src/spcs/services/student_import.py` (self-refactor) | exact |
| `src/spcs/models/__init__.py` | config | — | `src/spcs/models/__init__.py` | exact |
| `alembic/env.py` | config | — | `alembic/env.py` | exact |
| `tests/unit/test_filename_matcher.py` | test | transform | `tests/unit/test_student_number.py` | role-match |
| `tests/unit/test_document_scan_service.py` | test | batch | `tests/unit/test_student_import_service.py` | exact |
| `tests/integration/test_document_scan.py` | test | batch + CRUD | `tests/integration/test_student_import.py` | exact |
| `tests/fixtures/Student/` | test | file-I/O | `tests/unit/test_mount_validator.py` (`_create_valid_tree`) | partial |
| `tests/integration/test_migrations.py` | test | batch | `tests/integration/test_migrations.py` | exact |

## Pattern Assignments

### `src/spcs/services/document_scan.py` (service, batch + CRUD)

**Analog:** `src/spcs/services/student_import.py`

**Imports pattern** (lines 1-26):

```python
"""Student CSV import orchestration: header gate, staging, validation, upsert."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import UTC, datetime
from pathlib import Path

from sqlalchemy import func, select
from sqlalchemy.dialects.postgresql import insert

from spcs.config.settings import Settings
from spcs.db.session import SessionLocal
from spcs.models.scan_runs import ScanRun
from spcs.models.student_documents import StudentDocument
from spcs.services.audit import log_event
from spcs.services.mount_validator import MountValidator
```

*Adapt for scan:* replace import/staging models with `ScanRun`, `StudentDocument`, `DocumentType`, `ScanOrphan`; add `filename_matcher` imports.

**Result dataclass pattern** (lines 38-52):

```python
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
```

*Adapt for scan:* `ScanResult` with `scan_run_id`, `files_scanned`, `files_linked`, `orphans_found`, `links_cleared`, `links_updated` per D-06.

**Service lifecycle + session pattern** (lines 64-73, 79-98):

```python
class StudentImportService:
    """Orchestrates CSV read, staging, validation, and production upsert."""

    def run(self, path: Path) -> ImportResult:
        """Import students from a CSV file path."""
        session = SessionLocal()
        try:
            return self._run(session, path)
        finally:
            session.close()

    def _run(self, session, path: Path) -> ImportResult:
        # ...
        import_run = ImportRun(
            started_at=datetime.now(UTC),
            source_filename=source_filename,
            total_rows=len(raw_rows),
            status="running",
        )
        session.add(import_run)
        session.flush()

        import_id = import_run.id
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
```

*Adapt for scan:* Create `ScanRun(status="running")` at start; call `MountValidator(settings).validate_or_raise()` before walk; emit `scan.started` / `scan.completed` via fresh session helper.

**PostgreSQL upsert pattern** (lines 227-255):

```python
        upsert_rows = [
            {
                "student_number": row.student_number,
                "full_name": row.full_name,
                # ...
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
```

*Adapt for scan:* Use `insert(StudentDocument).values(rows)` with `on_conflict_do_update(constraint="uq_student_document", set_={...})` updating `relative_path`, `file_size`, `last_seen_at` per RESEARCH Pattern 3. Chunk rows (~500) within one transaction.

**Completion + audit pattern** (lines 261-285, 389-395):

```python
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


def _log_import_event(event_type: str, details: dict) -> None:
    """Write import lifecycle event after main transaction commit (Pitfall 6)."""
    audit_session = SessionLocal()
    try:
        log_event(audit_session, event_type, details, actor="system")
    finally:
        audit_session.close()
```

*Adapt for scan:* `_log_scan_event("scan.completed", {...})` with duplicate-conflict details in JSONB (D-02); never audit inside rolled-back transaction.

**Mount validation call** — mirror `bootstrap.py` lines 45-49:

```python
    result = MountValidator(settings).validate()
    if not result.success:
        log_event(session, "mount.error", {"errors": result.errors})
```

*Use `validate_or_raise()` in scan service per Phase 1 D-05.*

---

### `src/spcs/services/filename_matcher.py` (utility, transform)

**Analog:** `src/spcs/services/student_import.py` (`_student_has_matching_file`, lines 55-61, 364-386) + `src/spcs/services/mount_validator.py` (folder walk)

**Existing partial matcher to refactor** (lines 55-61, 364-386):

```python
_PDF_PREFIXES: dict[str, str] = {
    "Academic": "AC",
    "ECA": "ECA",
    "Reference": "R",
    "Testimonial": "T",
    "Transcript": "TR",
}

def _student_has_matching_file(data_root: Path, student_number: str) -> bool:
    """Return True when any document folder contains a file for the student number."""
    for folder in DEFAULT_FOLDERS:
        folder_path = data_root / folder.name
        if not folder_path.is_dir():
            continue

        if folder.name == "Picture":
            for ext in ("jpg", "JPG"):
                pattern = f"{student_number}.{ext}"
                if folder.scan_depth == ScanDepth.RECURSIVE:
                    if any(folder_path.rglob(pattern)):
                        return True
                elif (folder_path / pattern).is_file():
                    return True
            continue

        prefix = _PDF_PREFIXES.get(folder.name, "")
        pdf_path = folder_path / f"{prefix}{student_number}.pdf"
        if pdf_path.is_file():
            return True

    return False
```

**Replace with DB-driven matcher** — compile patterns from `DocumentType.filename_pattern` with `re.IGNORECASE` (migration 002 seed, lines 32-79):

```python
# From alembic/versions/002_seed_document_types.py
"filename_pattern": r"^(?P<num>\d+)\.(?i:jpg|jpeg)$",  # picture
"filename_pattern": r"^AC(?P<num>\d+)\.pdf$",           # academic
```

**Folder walk pattern** from `mount_validator.py` (lines 11, 98-99, 121-126):

```python
PLACEHOLDER_FILENAME = "FileNotExist.txt"

            real_files = [path for path in counted_files if path.name != PLACEHOLDER_FILENAME]

def _count_files(folder_path: Path, scan_depth: ScanDepth) -> list[Path]:
    """Return file paths counted for empty/placeholder checks per D-03."""
    if scan_depth is ScanDepth.RECURSIVE:
        return [path for path in folder_path.rglob("*") if path.is_file()]

    return [path for path in folder_path.iterdir() if path.is_file()]
```

**Student number normalization** — delegate to `src/spcs/services/student_number.py` (lines 8-20):

```python
def normalize_student_number(raw: str) -> str:
  # ...
    return cleaned.zfill(6)
```

**Relative path normalization** — use `paths.py` safety when resolving stored paths (lines 6-17):

```python
def resolve_document_path(data_root: Path, relative_path: str) -> Path:
    root = data_root.resolve()
    full = (root / relative_path).resolve()
    if not full.is_relative_to(root):
        raise ValueError("Path escapes DATA_ROOT")
    return full
```

*New module exports:* `compile_pattern()`, `match_filename()`, `canonical_basename()`, `normalize_relative_path()`, `iter_scannable_files()`, `student_has_matching_file()` (boolean wrapper for import sanity check).

---

### `src/spcs/models/scan_orphans.py` (model, CRUD)

**Analog:** `src/spcs/models/import_errors.py`

**Model pattern** (lines 1-17):

```python
"""Import row-level error quarantine model."""

from sqlalchemy import ForeignKey, Integer, Text
from sqlalchemy.orm import Mapped, mapped_column

from spcs.db.base import Base


class ImportError(Base):
    """Row-level validation errors from CSV import."""

    __tablename__ = "import_errors"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    import_id: Mapped[int] = mapped_column(ForeignKey("import_runs.id"), index=True)
    row_no: Mapped[int] = mapped_column(Integer)
    error_message: Mapped[str | None] = mapped_column(Text)
```

*Adapt for scan:* `ScanOrphan` with FK to `scan_runs.id`, columns `relative_path` (Text), `document_type_code` (String), `detected_at` (DateTime timezone=True). Mirror `ScanRun` sibling relationship like `ImportError` → `ImportRun`.

**Scan run parent model** — `src/spcs/models/scan_runs.py` (lines 11-22):

```python
class ScanRun(Base):
    """Audit record for a document folder scan."""

    __tablename__ = "scan_runs"

    id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
    started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    files_scanned: Mapped[int | None] = mapped_column(Integer)
    files_linked: Mapped[int | None] = mapped_column(Integer)
    orphans_found: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str | None] = mapped_column(String(32))
```

---

### `alembic/versions/003_scan_orphans.py` (migration, batch)

**Analog:** `alembic/versions/001_initial_schema.py` (child table + FK pattern)

**Header + revision chain** (lines 1-17):

```python
"""Create full v1 schema.

Revision ID: 001
Revises:
Create Date: 2026-06-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op
from sqlalchemy.dialects import postgresql

revision: str = "001"
down_revision: str | None = None
```

*Adapt:* `revision: str = "003"`, `down_revision: str | None = "002"`.

**Child table with FK + index** — mirror `import_errors` in 001 (lines 117+ area) and `student_documents` unique constraint style (lines 90-116):

```python
    op.create_table(
        "student_documents",
        sa.Column("id", sa.Integer(), sa.Identity(), nullable=False),
        sa.Column("student_number", sa.Text(), nullable=False),
        sa.Column("document_type_id", sa.Integer(), nullable=False),
        sa.Column("relative_path", sa.Text(), nullable=False),
        sa.Column("file_size", sa.BigInteger(), nullable=True),
        sa.Column("last_seen_at", sa.DateTime(timezone=True), nullable=True),
        sa.ForeignKeyConstraint(["document_type_id"], ["document_types.id"]),
        sa.ForeignKeyConstraint(["student_number"], ["students.student_number"]),
        sa.PrimaryKeyConstraint("id"),
        sa.UniqueConstraint(
            "student_number", "document_type_id", name="uq_student_document"
        ),
    )
```

*Create `scan_orphans` with FK to `scan_runs.id`, index on `scan_run_id`. Optional: add `links_cleared`/`links_updated` columns to `scan_runs` per RESEARCH open question A3.*

**Downgrade pattern** from `002_seed_document_types.py` (lines 84-90):

```python
def downgrade() -> None:
    op.execute(
        sa.text(
            "DELETE FROM document_types WHERE code IN "
            "('picture', 'academic', 'eca', 'reference', 'testimonial', 'transcript')"
        )
    )
```

*Use `op.drop_table("scan_orphans")` in downgrade.*

---

### `src/spcs/cli.py` (route, request-response) — MODIFY

**Analog:** existing `import_app` subcommand (lines 14-72)

**Typer sub-app registration** (lines 14-16):

```python
app = typer.Typer()
import_app = typer.Typer()
app.add_typer(import_app, name="import")
```

*Add:* `scan_app = typer.Typer()` + `app.add_typer(scan_app, name="scan")`.

**Rich summary table** (lines 19-33):

```python
def _render_summary(result: ImportResult) -> None:
    console = Console()
    console.print(f"[bold]Import run ID:[/bold] {result.import_id}")

    table = Table(title=f"Import #{result.import_id} — {result.source_filename}")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", justify="right", style="green")
    for label, value in [
        ("Accepted", result.accepted),
        ("Created", result.created),
        ("Updated", result.updated),
        ("Rejected", result.rejected),
    ]:
        table.add_row(label, str(value))
    console.print(table)
```

*Adapt for scan:* `_render_scan_summary(result: ScanResult)` with `files_scanned`, `files_linked`, `orphans_found`, `links_cleared`, `links_updated` — counts only per D-06/D-09; no per-row orphan or conflict listings.

**Command handler** (lines 60-72):

```python
@import_app.command("students")
def import_students(
    file: Annotated[
        Path,
        typer.Argument(exists=True, file_okay=True, dir_okay=False, readable=True),
    ],
) -> None:
    """Import student roster from a canonical-template CSV file."""
    service = StudentImportService()
    result = service.run(file)
    _render_summary(result)
    if result.rejected > 0 or result.header_error:
        raise typer.Exit(code=1)
```

*Add `@scan_app.command("documents")` calling `DocumentScanService().run()` with no file argument (uses `Settings().data_root`). Exit code 1 on mount validation failure.*

---

### `src/spcs/services/student_import.py` (service, transform) — MODIFY

**Analog:** self — replace inline matcher with shared module import

**Call site to update** (lines 287-289, 349-351):

```python
        missing_file_count = count_students_without_files(
            _resolve_data_root(), student_numbers
        )

    for student_number in student_numbers:
        if not _student_has_matching_file(data_root, student_number):
            missing += 1
```

*Change:* `from spcs.services.filename_matcher import student_has_matching_file` (or equivalent); delete `_PDF_PREFIXES`, `_student_has_matching_file` (lines 55-61, 364-386). Keep `count_students_without_files` signature unchanged for CLI warning compatibility.

---

### `src/spcs/models/__init__.py` (config) — MODIFY

**Analog:** existing barrel export (lines 1-21)

```python
from spcs.models.scan_runs import ScanRun
from spcs.models.student_documents import StudentDocument

__all__ = [
    "AuditLog",
    # ...
    "ScanRun",
    "StudentDocument",
]
```

*Add:* `from spcs.models.scan_orphans import ScanOrphan` and `"ScanOrphan"` to `__all__`.

---

### `alembic/env.py` (config) — MODIFY

**Analog:** existing model registration (lines 10-19)

```python
from spcs.models import (  # noqa: F401 — register models on metadata
    AuditLog,
    DocumentType,
    ImportError,
    ImportRun,
    ScanRun,
    Student,
    StudentDocument,
    StudentsStaging,
)
```

*Add `ScanOrphan` to import list.*

---

### `tests/unit/test_filename_matcher.py` (test, transform)

**Analog:** `tests/unit/test_student_number.py`

**Test structure** (lines 1-28):

```python
"""Unit tests for student number normalization (STUD-04, D-05–D-07)."""

import pytest

from spcs.services.student_number import normalize_student_number


def test_pad_to_six_digits() -> None:
    """Numeric IDs left-pad to 6 digits (11018 → 011018)."""
    assert normalize_student_number("11018") == "011018"


def test_rejects_non_digits() -> None:
    """student_number must contain digits only."""
    with pytest.raises(ValueError, match="digits only"):
        normalize_student_number("abc")
```

*Test cases:* case-insensitive `ac001234.pdf` → academic; picture `.jpeg`; canonical tie-break (D-01); `normalize_relative_path` lowercase ext (D-11); placeholder skip; no match for near-miss files (D-12).

---

### `tests/unit/test_document_scan_service.py` (test, batch)

**Analog:** `tests/unit/test_student_import_service.py`

**Env bootstrap + fixtures** (lines 1-18):

```python
"""Unit tests for StudentImportService validation pipeline."""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://spcs:changeme@localhost:5432/spcs")
os.environ.setdefault("DATA_ROOT", "/data/Student")

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "csv"
```

*Use `FIXTURES_DIR = ... / "fixtures" / "Student"` for filesystem fixtures.*

**Session mock pattern** (lines 21-29, 32-46):

```python
def _make_session_mock() -> MagicMock:
    session = MagicMock()

    def add_side_effect(obj):
        if hasattr(obj, "id") and getattr(obj, "id", None) is None:
            obj.id = 1

    session.add.side_effect = add_side_effect
    return session


@patch("spcs.services.student_import.SessionLocal")
def test_rejects_invalid_rows(mock_session_local: MagicMock) -> None:
    session = _make_session_mock()
    mock_session_local.return_value = session
    # ...
    session.execute.assert_not_called()
```

*Patch `spcs.services.document_scan.SessionLocal`; test walk depths, stale delete logic, orphan detection with mocked DB execute.*

---

### `tests/integration/test_document_scan.py` (test, batch + CRUD)

**Analog:** `tests/integration/test_student_import.py`

**Skip guard + service invocation** (lines 19-35):

```python
@pytest.mark.integration
def test_import_valid_csv(database_url: str | None) -> None:
    """Import valid.csv creates students with normalized student_number."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal
    from spcs.services.student_import import StudentImportService

    session = SessionLocal()
    try:
        count_before = session.scalar(select(func.count()).select_from(Student)) or 0
    finally:
        session.close()

    service = StudentImportService()
    result = service.run(VALID_CSV)
```

*Pattern:* `@pytest.mark.integration`, skip without `DATABASE_URL`, import service inside test, assert DB state via `SessionLocal`.*

**Idempotent re-run test** — mirror `test_reimport_upserts` (lines 105-148): run scan twice, assert identical `student_documents` row count, no duplicates.

**Assertions to add:** `ScanRun` counts populated; `scan_orphans` rows tied to `scan_run_id`; stale file deletes link row (D-04); path move updates `relative_path` (D-05).

---

### `tests/fixtures/Student/` (test, file-I/O)

**Analog:** `tests/unit/test_mount_validator.py` (`_create_valid_tree`, lines 14-20)

```python
def _create_valid_tree(root: Path) -> None:
    """Create all six subfolders with at least one real file each."""
    for folder in DEFAULT_FOLDERS:
        folder_path = root / folder.name
        folder_path.mkdir(parents=True)
        (folder_path / "sample.txt").write_text("data", encoding="utf-8")
```

*Fixture tree needs:* matched files per type, duplicate `AC001234 (1).pdf` vs canonical `AC001234.pdf`, orphan `AC999999.pdf`, case variant `ac001234.pdf`, nested `Picture/Archive/2024/011018.jpg`, moved picture scenario.

---

### `tests/integration/test_migrations.py` (test, batch) — MODIFY

**Analog:** self (lines 8-17, 51-55)

```python
EXPECTED_TABLES = (
    "students",
    "document_types",
    "student_documents",
    # ...
    "import_errors",
)
```

*Add `"scan_orphans"` to `EXPECTED_TABLES` after migration 003.*

---

## Shared Patterns

### Post-Commit Audit (Pitfall 6)
**Source:** `src/spcs/services/student_import.py` lines 389-395, `src/spcs/services/audit.py` lines 13-27
**Apply to:** `document_scan.py` — all `scan.started`, `scan.completed`, duplicate-conflict events

```python
def log_event(
    session: Session,
    event_type: str,
    details: dict[str, Any],
    actor: str = "system",
) -> None:
    """Insert an audit_log row and commit."""
    record = AuditLog(
        event_type=event_type,
        occurred_at=datetime.now(UTC),
        actor=actor,
        details=details,
    )
    session.add(record)
    session.commit()
```

### Mount Validation Gate
**Source:** `src/spcs/services/mount_validator.py` lines 113-118
**Apply to:** `document_scan.py` CLI entry — before filesystem walk

```python
    def validate_or_raise(self) -> MountValidationResult:
        """Validate and raise MountValidationError on fatal failure."""
        result = self.validate()
        if not result.success:
            raise MountValidationError(result)
        return result
```

### PostgreSQL Upsert on Unique Constraint
**Source:** `src/spcs/services/student_import.py` lines 241-255
**Apply to:** `document_scan.py` link persistence — target `uq_student_document`

```python
        session.execute(
            stmt.on_conflict_do_update(
                index_elements=[Student.student_number],
                set_=update_cols,
            )
        )
```

*For `StudentDocument`, use `constraint="uq_student_document"` per RESEARCH Pattern 3.*

### Student Number Normalization
**Source:** `src/spcs/services/student_number.py`
**Apply to:** `filename_matcher.py`, `document_scan.py` — all extracted `num` groups before DB lookup

### Path Safety
**Source:** `src/spcs/paths.py`
**Apply to:** Stale-link reconciliation — verify file existence via `resolve_document_path(data_root, relative_path)`

### Placeholder File Skip
**Source:** `src/spcs/services/mount_validator.py` line 11
**Apply to:** `filename_matcher.py` file iteration — skip `FileNotExist.txt`

### Relative Path Storage (no Student/ prefix)
**Source:** `src/spcs/paths.py` lines 9-10, CONTEXT D-11
**Apply to:** All `relative_path` writes — `file.relative_to(data_root).as_posix()` with lowercase extension

### Model Registration for Alembic
**Source:** `src/spcs/models/__init__.py`, `alembic/env.py`
**Apply to:** New `ScanOrphan` model must appear in both files

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| *(none)* | — | — | All planned files have codebase analogs; `filename_matcher.py` is greenfield logic but extracts/refactors existing `_student_has_matching_file` |

## Metadata

**Analog search scope:** `src/spcs/services/`, `src/spcs/models/`, `src/spcs/cli.py`, `src/spcs/paths.py`, `alembic/versions/`, `tests/unit/`, `tests/integration/`
**Files scanned:** 39 Python source/test files
**Pattern extraction date:** 2026-06-22
