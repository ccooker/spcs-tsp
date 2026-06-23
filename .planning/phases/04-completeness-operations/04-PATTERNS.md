# Phase 4: Completeness & Operations - Pattern Map

**Mapped:** 2026-06-23
**Files analyzed:** 7
**Analogs found:** 6 / 7

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `alembic/versions/004_completeness_status.py` | migration | transform | `alembic/versions/003_scan_orphans.py` | role-match |
| `src/spcs/services/completeness.py` | service | batch | `src/spcs/services/document_scan.py` | role-match |
| `src/spcs/cli.py` | route | request-response | `src/spcs/cli.py` (existing import/scan) | exact |
| `README.md` | config | — | `README.md` (Quickstart/Verify sections) | partial |
| `tests/unit/test_completeness_service.py` | test | batch | `tests/unit/test_student_import_service.py` | role-match |
| `tests/integration/test_completeness_report.py` | test | batch | `tests/integration/test_document_scan.py` | role-match |
| `tests/integration/test_migrations.py` | test | batch | `tests/integration/test_migrations.py` (self) | exact |

## Pattern Assignments

### `alembic/versions/004_completeness_status.py` (migration, transform)

**Analog:** `alembic/versions/003_scan_orphans.py` (revision chain) + `alembic/versions/002_seed_document_types.py` (`op.execute` downgrade)

**Revision header pattern** (003 lines 1-16):

```python
"""Create scan_orphans table for orphan file persistence.

Revision ID: 003
Revises: 002
Create Date: 2026-06-22
"""

from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = "003"
down_revision: str | None = "002"
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None
```

*Adapt:* `revision: str = "004"`, `down_revision: str | None = "003"`, docstring references `completeness_status` view.

**`op.execute` pattern** (002 lines 84-90 — only existing raw SQL in migrations):

```python
def downgrade() -> None:
    op.execute(
        sa.text(
            "DELETE FROM document_types WHERE code IN "
            "('picture', 'academic', 'eca', 'reference', 'testimonial', 'transcript')"
        )
    )
```

*Apply:* Use bare `op.execute("""...""")` for `CREATE VIEW` in upgrade and `DROP VIEW IF EXISTS completeness_status` in downgrade (no ORM model; autogenerate must not pick up the view). View SQL joins `students`, `document_types`, `student_documents` per RESEARCH Pattern 1 — use `folder_name AS document_type_name`, `(sd.id IS NOT NULL) AS is_present`, `WHERE dt.required = TRUE`.

**No analog for CREATE VIEW:** First view in repo; follow RESEARCH.md Pattern 1 skeleton. Do not add view to `Base.metadata`.

---

### `src/spcs/services/completeness.py` (service, batch)

**Analog:** `src/spcs/services/document_scan.py` (SessionLocal lifecycle) + `src/spcs/services/student_number.py` (lookup normalization)

**Imports and dataclass result pattern** (document_scan.py lines 1-47):

```python
"""Document folder scan orchestration: walk, match, link, and orphan persistence."""

from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import UTC, datetime

from sqlalchemy import delete, func, select

from spcs.config.settings import Settings
from spcs.db.session import SessionLocal
```

*Adapt:* Replace write imports with `from sqlalchemy import text, select`. Add `@dataclass` result types: `CohortRow`, `ChecklistRow`, `StudentHeader`. No audit calls (read-only per D-18).

**Session lifecycle pattern** (document_scan.py lines 49-58):

```python
class DocumentScanService:
    """Walk DATA_ROOT, link matched files to students, persist orphans."""

    def run(self) -> ScanResult:
        """Run a full document scan against configured DATA_ROOT."""
        session = SessionLocal()
        try:
            return self._run(session)
        finally:
            session.close()
```

*Apply:* `CompletenessService` with `get_cohort(class_name, year) -> list[CohortRow]` and `get_checklist(raw_number: str) -> tuple[StudentHeader, list[ChecklistRow]]`. Internal `_run`-style methods accept `session` for unit-test injection via `@patch("spcs.services.completeness.SessionLocal")`.

**Read query pattern** (new — no `text()` in codebase yet; follow SQLAlchemy 2.0 style from RESEARCH):

```python
from sqlalchemy import text

rows = session.execute(
    text(COHORT_SQL),
    {"class_name": class_name, "year": year},
).mappings().all()
```

*Apply:* Parameterized `:class_name` / `:year` for filters; never f-string user input. Cohort SQL uses CTE + `string_agg(...) FILTER (WHERE NOT is_present)`; sort `present_count ASC`. Map empty `missing_types` to `—` in Python before returning (D-12). Checklist: `ORDER BY sort_order`; path column = `relative_path or "MISSING"` (D-16).

**Student number normalization** (student_number.py lines 8-20):

```python
def normalize_student_number(raw: str) -> str:
    """Normalize a raw CSV student_number to 6-digit zero-padded text.

    Raises ValueError when empty, non-digit, or longer than 6 digits.
    """
    cleaned = raw.strip()
    if not cleaned:
        raise ValueError("student_number is required")
    if not re.fullmatch(r"\d+", cleaned):
        raise ValueError("student_number must contain digits only")
    if len(cleaned) > 6:
        raise ValueError("student_number exceeds 6 digits")
    return cleaned.zfill(6)
```

*Apply:* Call at start of `get_checklist`; verify student exists in `students` before querying view (exit 1 on unknown — RESEARCH A3).

---

### `src/spcs/cli.py` (route, request-response) — MODIFY

**Analog:** existing `import_app` / `scan_app` in same file

**Typer sub-app registration** (cli.py lines 16-20):

```python
app = typer.Typer()
import_app = typer.Typer()
scan_app = typer.Typer()
app.add_typer(import_app, name="import")
app.add_typer(scan_app, name="scan")
```

*Add:* `report_app = typer.Typer()` + `app.add_typer(report_app, name="report")`.

**Rich table renderer pattern** (cli.py lines 64-79):

```python
def _render_scan_summary(result: ScanResult) -> None:
    console = Console()
    console.print(f"[bold]Scan run ID:[/bold] {result.scan_run_id}")

    table = Table(title=f"Document Scan #{result.scan_run_id}")
    table.add_column("Metric", style="cyan")
    table.add_column("Count", justify="right", style="green")
    for label, value in [
        ("Files scanned", result.files_scanned),
        ("Files linked", result.files_linked),
        ...
    ]:
        table.add_row(label, str(value))
    console.print(table)
```

*Add:* `_render_cohort_report(rows)` with columns D-08 (`student_number`, `full_name`, `class_name`, `year`, `score`, `status`, `missing_types`); `_render_student_checklist(header, rows)` with header lines then six-row table (type, status, path). Use `—` for complete students' missing_types (D-12).

**Command handler with exit codes** (cli.py lines 82-107):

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


@scan_app.command("documents")
def scan_documents() -> None:
    """Scan document folders and link files to student records."""
    console = Console()
    service = DocumentScanService()
    try:
        result = service.run()
    except MountValidationError as exc:
        console.print(f"[red]Mount validation failed:[/red] {exc}")
        raise typer.Exit(code=1) from exc
    _render_scan_summary(result)
```

*Add:* `@report_app.command("roster")` with `--class` / `--year` optional Typer options; `@report_app.command("student")` with `student_number` argument. Exit 0 when report renders (even with missing docs); exit 1 on unknown student, `ValueError` from normalizer, or DB errors. Catch `ValueError` from `normalize_student_number` like scan catches `MountValidationError`.

---

### `README.md` (config) — MODIFY

**Analog:** existing Quickstart and Verify stack sections (README.md lines 11-58)

**Docker exec workflow pattern** (README lines 13-22, 44-58):

```bash
docker compose up --build

On startup the app container:

1. Waits for PostgreSQL to become healthy
2. Runs `spcs.bootstrap` — Alembic migrations, mount validation, audit logging
3. Stays idle (`tail -f /dev/null`) for `docker compose exec app <command>` workflows in later phases
```

```bash
docker compose exec -T app uv run python -c "from spcs.db.session import engine; engine.connect()"
```

*Add:* New **Admin workflow (OPS-01)** section after Quickstart with copy-paste sequence per D-19:

```bash
docker compose up --build -d
docker compose exec app uv run spcs import students /app/data/templates/students.csv
docker compose exec app uv run spcs scan documents
docker compose exec app uv run spcs report roster
docker compose exec app uv run spcs report student 11018
```

Update Phase 1 scope footer (lines 74-79) to reflect Phase 4 completeness commands. Document import → scan → report order (D-20, Pitfall 4).

---

### `tests/unit/test_completeness_service.py` (test, batch)

**Analog:** `tests/unit/test_student_import_service.py`

**Module setup and env defaults** (test_student_import_service.py lines 1-18):

```python
"""Unit tests for StudentImportService validation pipeline."""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://spcs:changeme@localhost:5432/spcs")
os.environ.setdefault("DATA_ROOT", "/data/Student")
```

**SessionLocal mock pattern** (test_student_import_service.py lines 21-46):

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
    """Invalid rows record import_errors and skip upsert per D-15."""
    session = _make_session_mock()
    mock_session_local.return_value = session

    from spcs.services.student_import import StudentImportService

    service = StudentImportService()
    result = service.run(BAD_DATE_CSV)
```

*Adapt:* Mock `session.execute(...).mappings().all()` to return fixture row dicts. Test: missing_types aggregation includes all absent types (COMP-02), score `4/6` formatting (D-07), empty missing → `—` (D-12), filter params passed to SQL. Patch target: `spcs.services.completeness.SessionLocal`.

**Normalizer unit tests** — reuse pattern from `tests/unit/test_student_number.py` (lines 8-28) for invalid `report student` input if tested at CLI layer instead.

---

### `tests/integration/test_completeness_report.py` (test, batch)

**Analog:** `tests/integration/test_document_scan.py`

**Skip guard and fixture helpers** (test_document_scan.py lines 20-37, 52-58):

```python
def _ensure_student(session, student_number: str) -> None:
    """Insert a minimal student row when absent."""
    existing = session.get(Student, student_number)
    if existing is None:
        session.add(
            Student(
                student_number=student_number,
                full_name=f"Test {student_number}",
            )
        )
        session.commit()


@pytest.mark.integration
def test_scan_links_matched_files(
    database_url: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scan links AC001234.pdf to student 001234 academic document type (LINK-02)."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")
```

*Apply:* `@pytest.mark.integration` on all tests. Use `_ensure_student` + insert partial `StudentDocument` rows for COMP-01/COMP-03/COMP-04 scenarios. Tests: `test_view_six_rows_per_student`, `test_cohort_report_filters_and_sort` (`--class`/`--year`), `test_student_checklist_paths` (MISSING label), never-scanned student (0/6, all missing). Query view directly via `text("SELECT ... FROM completeness_status ...")` to verify COMP-01/COMP-02.

**Service invocation pattern** (test_student_import.py lines 25-35):

```python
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

*Apply:* Import `CompletenessService`, call `get_cohort` / `get_checklist` against real DB after migration 004 applied.

---

### `tests/integration/test_migrations.py` (test, batch) — MODIFY

**Analog:** self (extend existing assertions)

**Idempotent upgrade + table checklist** (test_migrations.py lines 21-56):

```python
@pytest.mark.integration
def test_alembic_upgrade_head_is_idempotent(database_url: str | None) -> None:
    """upgrade head applies full schema and seed data; second run is a no-op."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    for _ in range(2):
        result = subprocess.run(
            ["uv", "run", "alembic", "upgrade", "head"],
            check=False,
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, result.stderr or result.stdout

    from spcs.db.session import engine

    with engine.connect() as connection:
        rows = connection.execute(
            text(
                """
                SELECT table_name
                FROM information_schema.tables
                WHERE table_schema = 'public'
                  AND table_type = 'BASE TABLE'
                ORDER BY table_name
                """
            )
        ).fetchall()
```

*Extend:* After upgrade, query `information_schema.views` for `completeness_status` OR `SELECT 1 FROM completeness_status LIMIT 1` (RESEARCH Pitfall 5). BASE TABLE list unchanged — views are not tables.

---

## Shared Patterns

### SessionLocal lifecycle
**Source:** `src/spcs/services/document_scan.py` (lines 52-58), `src/spcs/services/student_import.py` (lines 59-65)
**Apply to:** `CompletenessService` only (read-only; no audit session)

```python
session = SessionLocal()
try:
    return self._run(session, ...)
finally:
    session.close()
```

### Typer nested sub-apps
**Source:** `src/spcs/cli.py` (lines 16-20)
**Apply to:** New `report_app` registration

```python
report_app = typer.Typer()
app.add_typer(report_app, name="report")
```

### Rich terminal tables
**Source:** `src/spcs/cli.py` `_render_summary` / `_render_scan_summary` (lines 23-79)
**Apply to:** `_render_cohort_report`, `_render_student_checklist`

```python
console = Console()
table = Table(title="...")
table.add_column("Column", style="cyan")
table.add_row(...)
console.print(table)
```

### Student number normalization
**Source:** `src/spcs/services/student_number.py`
**Apply to:** `report student` CLI arg and `CompletenessService.get_checklist`

```python
from spcs.services.student_number import normalize_student_number

student_number = normalize_student_number(raw_number)
```

### Integration test skip guard
**Source:** `tests/conftest.py` (lines 15-18), used in all integration tests
**Apply to:** All new integration tests

```python
@pytest.fixture
def database_url() -> str | None:
    """Return DATABASE_URL when set for integration tests."""
    return os.environ.get("DATABASE_URL")
```

```python
if not database_url:
    pytest.skip("DATABASE_URL not set — run against Docker Compose stack")
```

### Parameterized SQL (security)
**Source:** RESEARCH Pattern 2 + existing SQLAlchemy session usage
**Apply to:** All completeness queries with `--class` / `--year` filters

```python
session.execute(text("... WHERE (:class_name IS NULL OR s.class_name = :class_name)"), {"class_name": class_name, "year": year})
```

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `alembic/versions/004_completeness_status.py` (CREATE VIEW body) | migration | transform | No existing view migrations; use RESEARCH Pattern 1 SQL + 002 `op.execute` style for downgrade only |

## Metadata

**Analog search scope:** `src/spcs/`, `alembic/versions/`, `tests/unit/`, `tests/integration/`, `README.md`
**Files scanned:** 46 Python source/test files + README
**Pattern extraction date:** 2026-06-23
