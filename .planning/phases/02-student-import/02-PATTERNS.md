# Phase 2: Student Import - Pattern Map

**Mapped:** 2026-06-22
**Files analyzed:** 12
**Analogs found:** 9 / 12

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/spcs/cli.py` | route | request-response | `src/spcs/bootstrap.py` | role-match |
| `src/spcs/schemas/student_csv.py` | utility | transform | `src/spcs/config/settings.py` | role-match |
| `src/spcs/services/student_import.py` | service | batch | `src/spcs/bootstrap.py` | role-match |
| `src/spcs/services/student_number.py` | utility | transform | `src/spcs/paths.py` | exact |
| `data/templates/students_import_template.csv` | config | — | — | no-analog |
| `pyproject.toml` (add `[project.scripts]`) | config | — | `pyproject.toml` | exact |
| `tests/unit/test_student_number.py` | test | transform | `tests/unit/test_paths.py` | exact |
| `tests/unit/test_student_csv_schema.py` | test | transform | `tests/unit/test_paths.py` | role-match |
| `tests/unit/test_student_import_service.py` | test | batch | `tests/unit/test_bootstrap_audit.py` | role-match |
| `tests/integration/test_student_import.py` | test | CRUD | `tests/integration/test_migrations.py` | role-match |
| `tests/fixtures/csv/*.csv` | config | file-I/O | `tests/unit/test_mount_validator.py` (`tmp_path`) | partial |
| `src/spcs/services/audit.py` | service | CRUD | (existing — reuse, no change) | exact |

**Not required (per RESEARCH):** Alembic migration for `updated_count` — counts computed at runtime.

## Pattern Assignments

### `src/spcs/cli.py` (route, request-response)

**Analog:** `src/spcs/bootstrap.py` (orchestration entry) + `02-RESEARCH.md` Pattern 6 (Typer)

**No existing Typer CLI** — first user-facing command. Copy session/settings wiring from bootstrap; use Typer nested subcommands from research.

**Imports pattern** (from `bootstrap.py` lines 3–15):

```python
from __future__ import annotations

import sys
from pathlib import Path

from spcs.config.settings import Settings
from spcs.db.session import SessionLocal
```

**Session + settings pattern** (from `bootstrap.py` lines 34–38):

```python
def main() -> None:
  settings = Settings()
  session = SessionLocal()
  # ... orchestration ...
```

**Typer nested subcommand pattern** (from `02-RESEARCH.md` — no codebase analog):

```python
import typer
from typing import Annotated

app = typer.Typer()
import_app = typer.Typer()
app.add_typer(import_app, name="import")

@import_app.command("students")
def import_students(
    file: Annotated[
        Path,
        typer.Argument(exists=True, file_okay=True, dir_okay=False, readable=True),
    ],
) -> None:
    result = run_import(file)
    render_summary(result)
    if result.rejected > 0 or result.header_error:
        raise typer.Exit(code=1)
```

**Exit-on-failure pattern** (from `bootstrap.py` lines 44–47):

```python
if not result.success:
    session.commit()
    sys.exit(1)
```

**Apply:** CLI calls `StudentImportService` only — no business logic in CLI module (ARCHITECTURE layered monolith). Add `[project.scripts] spcs = "spcs.cli:app"` per RESEARCH open question #2.

---

### `src/spcs/schemas/student_csv.py` (utility, transform)

**Analog:** `src/spcs/config/settings.py` (Pydantic imports/style) + `02-RESEARCH.md` Pydantic row validation example

**Imports pattern** (from `settings.py` lines 3–6):

```python
from pathlib import Path

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict
```

**For row schema, use `BaseModel` + `field_validator`** (not `BaseSettings`). Match project style: `from __future__ import annotations`, type hints with `| None`.

**Canonical headers constant** (from CONTEXT D-01/D-04):

```python
CANONICAL_HEADERS = [
    "student_number", "full_name", "class_name", "year",
    "date_of_birth", "gender", "contact", "enrollment_date",
]
```

**Core validation pattern** (from `02-RESEARCH.md` — implement in codebase):

```python
from datetime import date, datetime, timezone
from pydantic import BaseModel, field_validator

PLACEHOLDERS = {"N/A", "NA", "-"}

class StudentCsvRow(BaseModel):
    student_number: str
    full_name: str
    class_name: str | None = None
  # ... optional fields ...

    @field_validator(
        "class_name", "year", "gender", "contact",
        "date_of_birth", "enrollment_date",
        mode="before",
    )
    @classmethod
    def empty_to_none(cls, v: object) -> object:
        if v is None:
            return None
        if isinstance(v, str) and (not v.strip() or v.strip().upper() in PLACEHOLDERS):
            return None
        return v
```

**Apply:** Call `normalize_student_number()` from `student_number.py` in a `mode="before"` validator on `student_number`. Reject Excel serial dates via `iso_date_only` validator (D-10). `full_name` required after placeholder normalization (D-09).

---

### `src/spcs/services/student_number.py` (utility, transform)

**Analog:** `src/spcs/paths.py`

**Module docstring + pure function style** (from `paths.py` lines 1–17):

```python
"""Path resolution utilities for student documents."""

from pathlib import Path


def resolve_document_path(data_root: Path, relative_path: str) -> Path:
    """Resolve a stored document path under DATA_ROOT.
    ...
    """
```

**Core normalization** (from `02-RESEARCH.md` Pattern 3 — domain logic lives in thin pure functions):

```python
import re

def normalize_student_number(raw: str) -> str:
    cleaned = raw.strip()
    if not cleaned:
        raise ValueError("student_number is required")
    if not re.fullmatch(r"\d+", cleaned):
        raise ValueError("student_number must contain digits only")
    if len(cleaned) > 6:
        raise ValueError("student_number exceeds 6 digits")
    return cleaned.zfill(6)
```

**Apply:** Never `int()` the ID — TEXT PK (from `students.py` line 16). Shared with Phase 3 scan linking.

---

### `src/spcs/services/student_import.py` (service, batch)

**Analog:** `src/spcs/bootstrap.py` (orchestration flow) + `src/spcs/services/audit.py` (post-commit audit)

**Imports pattern** (from `bootstrap.py` lines 3–15):

```python
from __future__ import annotations

import sys
from pathlib import Path

from spcs.config.settings import Settings
from spcs.db.session import SessionLocal
from spcs.services.audit import log_event
```

**Orchestration flow** (from `bootstrap.py` lines 34–57 — adapt for import pipeline):

```python
def main() -> None:
    settings = Settings()
    session = SessionLocal()
    log_event(session, "startup.begin", {"data_root": str(settings.data_root)})
    # ... staged steps with early exit on failure ...
    log_event(session, "startup.complete", {})
```

**Staging insert pattern** — use ORM models matching existing schema:

```python
from spcs.models.import_runs import ImportRun
from spcs.models.students_staging import StudentsStaging
from spcs.models.import_errors import ImportError as ImportErrorRow
from spcs.models.students import Student
```

**Model field alignment** (from `students.py` lines 16–23, `students_staging.py` lines 16–25):

```python
student_number: Mapped[str] = mapped_column(Text, primary_key=True)  # Student
# Staging: same profile columns + import_id, row_no PK
```

**Transactional session pattern** (from `session.py` lines 8–10):

```python
settings = Settings()
engine = create_engine(settings.database_url, pool_pre_ping=True)
SessionLocal = sessionmaker(bind=engine, autoflush=False, autocommit=False)
```

Use `session.commit()` once after full pipeline; `session.rollback()` on catastrophic failure before exit.

**Audit AFTER main commit** (critical — from RESEARCH Pitfall 6):

```python
# audit.py lines 13-27 — each log_event commits immediately
def log_event(session: Session, event_type: str, details: dict[str, Any], actor: str = "system") -> None:
    record = AuditLog(...)
    session.add(record)
    session.commit()
```

Call `log_event()` with a **fresh** `SessionLocal()` after import transaction commits — do not call inside uncommitted import transaction.

**Upsert pattern** (from `02-RESEARCH.md` Pattern 4 — no codebase analog yet):

```python
from sqlalchemy.dialects.postgresql import insert
from sqlalchemy import func

stmt = insert(Student).values(rows)
update_cols = {
    c.name: func.coalesce(stmt.excluded[c.name], getattr(Student, c.name))
    for c in Student.__table__.columns
    if c.name not in ("student_number", "created_at")
}
update_cols["updated_at"] = func.now()
stmt = stmt.on_conflict_do_update(
    index_elements=[Student.student_number],
    set_=update_cols,
)
session.execute(stmt)
```

**CSV read pattern** (from `02-RESEARCH.md` Pattern 1):

```python
import csv

with path.open(encoding="utf-8-sig", newline="") as handle:
    reader = csv.DictReader(handle)
    if list(reader.fieldnames or []) != CANONICAL_HEADERS:
        raise HeaderMismatchError(...)
```

**File sanity check (D-08)** — reuse `MountValidator.DEFAULT_FOLDERS` from `mount_validator.py` lines 29–36:

```python
DEFAULT_FOLDERS: tuple[FolderConfig, ...] = (
    FolderConfig("Picture", ScanDepth.RECURSIVE),
    FolderConfig("Academic", ScanDepth.FLAT),
    # ...
)
```

Probe `data_root / folder.name` for files matching student number patterns (non-blocking warning after success).

**Import run model** (from `import_runs.py` lines 16–23):

```python
id: Mapped[int] = mapped_column(primary_key=True, autoincrement=True)
started_at: Mapped[datetime] = mapped_column(DateTime(timezone=True))
completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
source_filename: Mapped[str | None] = mapped_column(Text)
total_rows: Mapped[int | None] = mapped_column(Integer)
success_count: Mapped[int | None] = mapped_column(Integer)
error_count: Mapped[int | None] = mapped_column(Integer)
status: Mapped[str | None] = mapped_column(String(32))
```

Recommended status values: `running`, `completed`, `failed`.

**Import error model** (from `import_errors.py` lines 14–17):

```python
import_id: Mapped[int] = mapped_column(ForeignKey("import_runs.id"), index=True)
row_no: Mapped[int] = mapped_column(Integer)
error_message: Mapped[str | None] = mapped_column(Text)
```

**Apply:** Row numbers 1-based (header = line 1, first data row = line 2). All-or-nothing (D-15): zero production upsert when any validation/duplicate/header error.

---

### `data/templates/students_import_template.csv` (config)

**Analog:** None in repo

**Pattern:** Ship exact canonical headers (CONTEXT D-03) plus one example row. Headers must match `CANONICAL_HEADERS` byte-for-byte:

```
student_number,full_name,class_name,year,date_of_birth,gender,contact,enrollment_date
011018,Example Student,3A,2024,2010-05-15,F,555-0100,2024-09-01
```

Place under `data/templates/` per RESEARCH project structure.

---

### `pyproject.toml` (config — modify)

**Analog:** `pyproject.toml` (existing)

**Dependencies already present** (lines 7–14):

```toml
dependencies = [
    "sqlalchemy>=2.0.51",
    "pydantic>=2.13.4",
    "typer>=0.26.7",
    # ...
]
```

**Add console script** (from `02-RESEARCH.md`):

```toml
[project.scripts]
spcs = "spcs.cli:app"
```

**Pytest config** (lines 29–33) — reuse existing `testpaths` and `integration` marker:

```toml
[tool.pytest.ini_options]
testpaths = ["tests"]
markers = [
    "integration: marks tests that require a running Docker Compose stack",
]
```

---

### `tests/unit/test_student_number.py` (test, transform)

**Analog:** `tests/unit/test_paths.py`

**Structure** (from `test_paths.py` lines 1–20):

```python
"""Unit tests for INFR-04 document path resolution."""

from pathlib import Path

import pytest

from spcs.paths import resolve_document_path


def test_resolve_document_path_under_data_root(tmp_path: Path) -> None:
    """Valid relative_path resolves to a path under data_root."""
```

**Apply:** No `tmp_path` needed for pure normalizer. Test cases: pad `11018` → `011018`, reject letters, reject >6 digits, reject empty. Command: `uv run pytest tests/unit/test_student_number.py -x`.

---

### `tests/unit/test_student_csv_schema.py` (test, transform)

**Analog:** `tests/unit/test_paths.py` (assertion style) + Pydantic validation errors

**Invalid input test pattern** (from `test_paths.py` lines 22–29):

```python
with pytest.raises(ValueError, match="Path escapes DATA_ROOT"):
    resolve_document_path(data_root, "../../../etc/passwd")
```

**Apply:** Use `pytest.raises(ValidationError)` for Pydantic row failures. Test ISO date rejection, placeholder → None, future DOB rejection (D-12), Excel serial rejection (D-10).

---

### `tests/unit/test_student_import_service.py` (test, batch)

**Analog:** `tests/unit/test_bootstrap_audit.py`

**Env setup** (from `test_bootstrap_audit.py` lines 5–8):

```python
os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://spcs:changeme@localhost:5432/spcs")
os.environ.setdefault("DATA_ROOT", "/data/Student")
```

**Mock session pattern** (from `test_bootstrap_audit.py` lines 21–35):

```python
from unittest.mock import MagicMock, patch

def test_log_event_inserts_audit_log_row_with_system_actor() -> None:
    session = MagicMock()
    log_event(session, "startup.begin", {"phase": 1})
    session.add.assert_called_once()
    session.commit.assert_called_once()
```

**Bootstrap orchestration mock** (from `test_bootstrap_audit.py` lines 94–129):

```python
@patch("spcs.bootstrap.sys.exit")
@patch("spcs.bootstrap.MountValidator")
@patch("spcs.bootstrap.SessionLocal")
def test_mount_validation_failure_logs_mount_error_and_exits(...):
    session = MagicMock()
    mock_session_local.return_value = session
    # assert event_types from session.add.call_args_list
```

**Apply:** Mock `SessionLocal` for header mismatch, duplicate rows, invalid row quarantine — assert no upsert executed on failure. Use fixture CSV paths from `tests/fixtures/csv/`.

---

### `tests/integration/test_student_import.py` (test, CRUD)

**Analog:** `tests/integration/test_migrations.py` + `tests/integration/test_audit_startup.py`

**Skip when no DB** (from `test_audit_startup.py` lines 12–16):

```python
@pytest.mark.integration
def test_audit_log_contains_startup_events(database_url: str | None) -> None:
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")
```

**Session + select pattern** (from `test_audit_startup.py` lines 18–28):

```python
from spcs.db.session import SessionLocal
from sqlalchemy import select

session = SessionLocal()
try:
    rows = session.scalars(
        select(AuditLog).where(AuditLog.event_type == event_type)
    ).all()
finally:
    session.close()
```

**Table existence / DB connectivity** (from `test_migrations.py` lines 8–17, 35–55):

```python
EXPECTED_TABLES = (
    "students",
    "import_runs",
    "students_staging",
    "import_errors",
    # ...
)
```

**Apply:** Integration tests for STUD-01 (valid import creates students), STUD-03 (re-import upsert), STUD-05 (import_errors queryable by import_id). Assert `import_runs.success_count` / `error_count` after run.

---

### `tests/fixtures/csv/*.csv` (config, file-I/O)

**Analog:** `tests/unit/test_mount_validator.py` (`tmp_path` tree builder)

**Fixture file creation in tests** (from `test_mount_validator.py` lines 14–19):

```python
def _create_valid_tree(root: Path) -> None:
    for folder in DEFAULT_FOLDERS:
        folder_path = root / folder.name
        folder_path.mkdir(parents=True)
        (folder_path / "sample.txt").write_text("data", encoding="utf-8")
```

**Apply:** Prefer static fixtures in `tests/fixtures/csv/` (valid, bad-header, duplicate, bad-date, placeholder) referenced by path. Use `Path(__file__).parent / "fixtures" / "csv" / "valid.csv"` pattern.

---

## Shared Patterns

### SessionLocal + Settings
**Source:** `src/spcs/db/session.py`, `src/spcs/config/settings.py`
**Apply to:** `cli.py`, `student_import.py`, integration tests

```python
from spcs.config.settings import Settings
from spcs.db.session import SessionLocal

settings = Settings()
session = SessionLocal()
```

### Audit log_event (post-commit only for import)
**Source:** `src/spcs/services/audit.py` lines 13–27
**Apply to:** Import lifecycle events after main transaction

```python
def log_event(
    session: Session,
    event_type: str,
    details: dict[str, Any],
    actor: str = "system",
) -> None:
    record = AuditLog(
        event_type=event_type,
        occurred_at=datetime.now(UTC),
        actor=actor,
        details=details,
    )
    session.add(record)
    session.commit()
```

Event types: `import.started`, `import.completed`, `import.failed` (planner discretion).

### TEXT student_number — never int()
**Source:** `src/spcs/models/students.py` line 16, Phase 1 PATTERNS
**Apply to:** `student_number.py`, `student_csv.py`, upsert

```python
student_number: Mapped[str] = mapped_column(Text, primary_key=True)
```

### Relative paths / DATA_ROOT
**Source:** `src/spcs/paths.py`, `src/spcs/config/settings.py`
**Apply to:** File sanity check (D-08)

```python
data_root: Path = Field(alias="DATA_ROOT")
full = (data_root / relative_path).resolve()
if not full.is_relative_to(root):
    raise ValueError("Path escapes DATA_ROOT")
```

### Layered monolith — services not CLI
**Source:** Phase 1 PATTERNS, `ARCHITECTURE.md`
**Apply to:** All Phase 2 modules

```
cli.py → services/student_import.py → models + db/session
schemas/student_csv.py — validation only
services/student_number.py — shared pure utility
```

### Integration test marker + DATABASE_URL skip
**Source:** `tests/conftest.py` lines 8–18
**Apply to:** `test_student_import.py`

```python
@pytest.fixture
def database_url() -> str | None:
    return os.environ.get("DATABASE_URL")
```

### FERPA logging posture
**Source:** RESEARCH Security Domain
**Apply to:** All import code — log `import_id`, `row_no`, `student_number` only; no full PII in logs

### from __future__ import annotations
**Source:** `bootstrap.py`, `audit.py`, `mount_validator.py`
**Apply to:** All new Python modules in Phase 2

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| `data/templates/students_import_template.csv` | config | — | No template/data files in repo yet |
| `src/spcs/cli.py` (Typer/Rich specifics) | route | request-response | First CLI — Typer subcommands and Rich tables only in RESEARCH.md |
| PostgreSQL upsert in service | service | CRUD | No `insert().on_conflict_do_update()` usage in codebase yet — use RESEARCH Pattern 4 |

**Note:** Files with no codebase analog have **research-pattern** guidance in `02-RESEARCH.md` sections Pattern 1–7 and Code Examples. Planner should prefer live codebase excerpts above for session/audit/models/tests.

## Metadata

**Analog search scope:** `src/spcs/`, `tests/`, `alembic/`, `pyproject.toml`, Phase 1 `01-PATTERNS.md`
**Files scanned:** 25 Python files in `src/` and `tests/`
**Pattern extraction date:** 2026-06-22
**Consistency reference:** `.planning/phases/01-foundation/01-PATTERNS.md` (layered monolith, TEXT PK, audit-before-exit, relative paths)
