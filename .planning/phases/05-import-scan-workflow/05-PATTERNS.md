# Phase 5: Import-Scan Workflow - Pattern Map

**Mapped:** 2026-06-23
**Files analyzed:** 5
**Analogs found:** 5 / 5

## File Classification

| New/Modified File | Role | Data Flow | Closest Analog | Match Quality |
|-------------------|------|-----------|----------------|---------------|
| `src/spcs/services/import_scan_workflow.py` | service | batch (orchestration) | `src/spcs/services/student_import.py` + `src/spcs/services/document_scan.py` | partial (compose two services) |
| `src/spcs/cli.py` (modify) | route | request-response | `src/spcs/cli.py` (`import_students`, `scan_documents`) | exact |
| `tests/unit/test_import_scan_workflow.py` | test | — | `tests/unit/test_student_import_service.py` | role-match |
| `tests/integration/test_import_scan_workflow.py` | test | batch | `tests/integration/test_document_scan.py` | role-match |
| `README.md` (modify) | config/docs | — | `README.md` (Admin workflow section) | exact |

## Pattern Assignments

### `src/spcs/services/import_scan_workflow.py` (service, batch orchestration)

**Analog:** `src/spcs/services/student_import.py` (result dataclass + service class) and `src/spcs/services/document_scan.py` (second `run()` call)

No existing orchestrator in the codebase. Copy the **service skeleton** from `StudentImportService` / `DocumentScanService`: module docstring, `from __future__ import annotations`, dataclass result, class with `run()` and optional constructor DI for testability.

**Imports pattern** (from `student_import.py` lines 3-10, adapted):

```python
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from spcs.services.document_scan import DocumentScanService, ScanResult
from spcs.services.mount_validator import MountValidationError
from spcs.services.student_import import ImportResult, StudentImportService
```

**Result dataclass pattern** (`student_import.py` lines 39-53):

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

Apply same style for `ImportScanResult`: fields `import_result`, optional `scan_result`, `scan_skipped`, `scan_error`; computed `import_failed` / `succeeded` properties gate CLI exit codes.

**Service class + session boundary** (`document_scan.py` lines 49-58):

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

`ImportScanWorkflow` does **not** open its own session — each child service manages `SessionLocal` independently (D-06: separate transactions). Workflow only sequences `.run()` calls.

**Constructor DI for tests** (pattern from RESEARCH; no existing orchestrator — mirror how unit tests inject mocks into services via constructor):

```python
class ImportScanWorkflow:
    """Orchestrates CSV import followed by document scan (ENH-01)."""

    def __init__(
        self,
        import_service: StudentImportService | None = None,
        scan_service: DocumentScanService | None = None,
    ) -> None:
        self._import = import_service or StudentImportService()
        self._scan = scan_service or DocumentScanService()

    def run(self, csv_path: Path) -> ImportScanResult:
        ...
```

**Import failure gate** (must match `cli.py` lines 104-105 and `student_import.py` return on header mismatch lines 116-120):

```python
import_result = self._import.run(csv_path)

if import_result.rejected > 0 or import_result.header_error:
    return ImportScanResult(
        import_result=import_result,
        scan_skipped=True,
    )
```

Do **not** treat `missing_file_count > 0` as failure (D-08) — `import students` only exits 1 on `rejected` or `header_error`.

**Scan error handling** (mirror `cli.py` lines 113-117; catch at workflow layer so CLI stays thin):

```python
try:
    scan_result = self._scan.run()
except MountValidationError as exc:
    return ImportScanResult(
        import_result=import_result,
        scan_error=str(exc),
    )

return ImportScanResult(
    import_result=import_result,
    scan_result=scan_result,
)
```

**MountValidationError type** (`mount_validator.py` lines 49-55):

```python
class MountValidationError(Exception):
    """Raised when mount validation fails fatally."""

    def __init__(self, result: MountValidationResult) -> None:
        self.result = result
        message = "; ".join(result.errors) or "mount validation failed"
        super().__init__(message)
```

---

### `src/spcs/cli.py` (route, request-response) — MODIFY

**Analog:** `import_students` (lines 93-105) + `scan_documents` (lines 108-118)

Phase 5 adds the **first top-level** `@app.command` on root `app` (existing commands use sub-apps `import_app`, `scan_app`, `report_app`). Register explicitly as `"import-and-scan"` per D-01.

**Existing sub-app registration** (lines 25-31) — do not change:

```python
app = typer.Typer()
import_app = typer.Typer()
scan_app = typer.Typer()
report_app = typer.Typer()
app.add_typer(import_app, name="import")
app.add_typer(scan_app, name="scan")
app.add_typer(report_app, name="report")
```

**Import command pattern** (lines 93-105) — copy positional CSV arg and exit policy:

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

**Scan command pattern** (lines 108-118) — copy mount error rendering:

```python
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

**Combo handler shape** (new; combine above + reuse renderers D-09):

```python
@app.command("import-and-scan")
def import_and_scan(
    file: Annotated[
        Path,
        typer.Argument(exists=True, file_okay=True, dir_okay=False, readable=True),
    ],
) -> None:
    """Import student roster from CSV, then scan all document folders."""
    console = Console()
    result = ImportScanWorkflow().run(file)

    _render_summary(result.import_result)

    if result.scan_skipped:
        raise typer.Exit(code=1)

    if result.scan_error:
        console.print(f"[red]Mount validation failed:[/red] {result.scan_error}")
        raise typer.Exit(code=1)

    assert result.scan_result is not None
    _render_scan_summary(result.scan_result)
```

Add import: `from spcs.services.import_scan_workflow import ImportScanWorkflow`.

**Renderer reuse** (lines 34-90) — call verbatim; do not modify `_render_summary` or `_render_scan_summary`:

```python
def _render_summary(result: ImportResult) -> None:
    console = Console()
    console.print(f"[bold]Import run ID:[/bold] {result.import_id}")
    # ... Rich tables for metrics, header errors, row errors, missing-file warning

def _render_scan_summary(result: ScanResult) -> None:
    console = Console()
    console.print(f"[bold]Scan run ID:[/bold] {result.scan_run_id}")
    # ... Rich table for files_scanned, files_linked, orphans, links_cleared, links_updated
```

**Do not modify** `import_students` or `scan_documents` bodies (D-03).

---

### `tests/unit/test_import_scan_workflow.py` (test)

**Analog:** `tests/unit/test_student_import_service.py` (mock injection) — but workflow unit tests inject **service mocks** directly, not `SessionLocal` patches.

**Module header + env defaults** (`test_student_import_service.py` lines 1-18):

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

For workflow tests, prefer direct `MagicMock()` services passed to `ImportScanWorkflow(import_svc, scan_svc)` — no DB, no `SessionLocal` patch.

**Mock injection pattern** (from RESEARCH; aligns with constructor DI):

```python
def test_workflow_skips_scan_on_header_error() -> None:
    import_svc = MagicMock()
    import_svc.run.return_value = ImportResult(
        import_id=1,
        source_filename="bad.csv",
        rejected=1,
        header_error=True,
    )
    scan_svc = MagicMock()

    result = ImportScanWorkflow(import_svc, scan_svc).run(Path("bad.csv"))

    assert result.scan_skipped is True
    assert result.scan_result is None
    scan_svc.run.assert_not_called()
```

**Required unit test cases** (from RESEARCH Validation Architecture):
- Skip scan on import failure (`rejected > 0` or `header_error`)
- Return `scan_error` after successful import when scan raises `MountValidationError`
- Success path calls both services and returns `scan_result`
- `missing_file_count > 0` on import does not skip scan

---

### `tests/integration/test_import_scan_workflow.py` (test)

**Analog:** `tests/integration/test_document_scan.py` (helpers + idempotency) and `tests/integration/test_student_import.py` (import integration)

**Module docstring + imports** (`test_document_scan.py` lines 1-17):

```python
"""Integration tests for document scan linking (LINK-01, LINK-02, LINK-05)."""

from __future__ import annotations

import shutil
from pathlib import Path

import pytest
from sqlalchemy import func, select

from spcs.models.document_types import DocumentType
from spcs.models.scan_orphans import ScanOrphan
from spcs.models.scan_runs import ScanRun
from spcs.models.student_documents import StudentDocument
from spcs.models.students import Student

FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "Student"
```

**Reusable helpers** (`test_document_scan.py` lines 20-62) — import or duplicate for combo tests:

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


def _copy_fixtures_to(tmp_path: Path) -> Path:
    """Copy fixture tree to tmp_path for destructive stale/move scenarios."""
    target = tmp_path / "Student"
    shutil.copytree(FIXTURES_DIR, target)
    return target


def _count_student_document_pairs(session) -> int:
    """Count distinct (student_number, document_type_id) link pairs."""
    return session.scalar(
        select(func.count())
        .select_from(
            select(StudentDocument.student_number, StudentDocument.document_type_id)
            .distinct()
            .subquery()
        )
    ) or 0
```

**Integration test scaffold** (`test_document_scan.py` lines 65-71, 161-172):

```python
@pytest.mark.integration
def test_scan_links_matched_files(
    database_url: str | None, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Scan links AC001234.pdf to student 001234 academic document type (LINK-02)."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    monkeypatch.setenv("DATA_ROOT", str(FIXTURES_DIR))
```

**Idempotency comparison pattern** (`test_document_scan.py` lines 161-197):

```python
@pytest.mark.integration
def test_scan_idempotent(
    database_url: str | None,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
) -> None:
    """Second scan produces same link count with no duplicate pairs (LINK-04)."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    test_students = ("001234", "011018")
    data_root = _copy_fixtures_to(tmp_path)
    monkeypatch.setenv("DATA_ROOT", str(data_root))
    # ... run service twice, assert count stable
```

For `test_combo_equivalent_to_sequential`: run `ImportScanWorkflow().run(VALID_CSV)` vs `StudentImportService().run(VALID_CSV)` then `DocumentScanService().run()` on isolated fixture students; assert equivalent link pair counts and result metrics. Use `FIXTURES_DIR` parent for CSV: `tests/fixtures/csv/valid.csv` (from `test_student_import.py` lines 12-13).

**Import integration CSV fixture** (`test_student_import.py` lines 12-16, 34-39):

```python
FIXTURES_DIR = Path(__file__).resolve().parent.parent / "fixtures" / "csv"
VALID_CSV = FIXTURES_DIR / "valid.csv"

service = StudentImportService()
result = service.run(VALID_CSV)

assert result.rejected == 0
assert result.header_error is False
```

---

### `README.md` (config/docs) — MODIFY

**Analog:** `README.md` lines 25-58 (Admin workflow OPS-01)

**Current three-step structure** (lines 25-58) — restructure per D-13–D-16:

```markdown
## Admin workflow (OPS-01)

Run the full import → scan → report sequence inside the Docker app container. Completeness reports reflect the database link state from the **last scan** — run `spcs scan documents` after adding or changing files on disk, then run report commands.

```bash
docker compose up --build -d
```

**1. Import students** from a CSV file (example path under the mounted templates directory):

```bash
docker compose exec app uv run spcs import students /app/data/templates/students.csv
```

**2. Scan documents** to refresh file links ...
```

**Target structure** (D-13 primary combo, D-15 reports step 2, D-14 advanced subsection, D-16 docker example):

- Lead with **Recommended refresh**: `docker compose exec app uv run spcs import-and-scan /app/data/templates/students.csv`
- **Step 2**: report commands (`report roster`, `report student`)
- **Advanced / step-by-step**: individual `import students` and `scan documents` for partial operations
- Keep optional cohort filters and existing Data layout / Troubleshooting sections unchanged

Preserve existing tone: copy-paste `docker compose exec app uv run spcs ...` blocks, path `/app/data/templates/students.csv`.

---

## Shared Patterns

### Thin CLI, Fat Service
**Source:** `src/spcs/cli.py` (`import_students`, `scan_documents`)
**Apply to:** `import_and_scan` command and all future workflow entrypoints

CLI instantiates service, calls `.run()`, renders results, maps failures to `typer.Exit(code=1)`. No business logic in CLI (D-04).

### Exit Code Policy
**Source:** `src/spcs/cli.py` lines 104-105, 116-117
**Apply to:** `import_and_scan` handler

```python
if result.rejected > 0 or result.header_error:
    raise typer.Exit(code=1)
# scan path:
console.print(f"[red]Mount validation failed:[/red] {exc}")
raise typer.Exit(code=1) from exc
```

Combo exits 0 only when both import and scan succeed (D-07).

### Rich Summary Rendering
**Source:** `src/spcs/cli.py` lines 34-90
**Apply to:** Combo output (D-09, D-10, D-11, D-12)

Always call `_render_summary` first. On import failure, stop before scan renderer. On scan failure, show import summary then red mount error — no scan table.

### Separate Service Transactions
**Source:** `student_import.py` lines 59-65, `document_scan.py` lines 52-58
**Apply to:** `ImportScanWorkflow` — never wrap both in one session

Each service opens/closes its own `SessionLocal`. Import commits before scan starts; scan failure does not roll back import (D-06).

### Integration Test Guards
**Source:** `tests/conftest.py` lines 15-18, all `@pytest.mark.integration` tests
**Apply to:** `tests/integration/test_import_scan_workflow.py`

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

### Typer Path Validation (ASVS V5)
**Source:** `cli.py` lines 95-98
**Apply to:** `import_and_scan` positional CSV — identical constraints to `import students`

```python
file: Annotated[
    Path,
    typer.Argument(exists=True, file_okay=True, dir_okay=False, readable=True),
],
```

## No Analog Found

| File | Role | Data Flow | Reason |
|------|------|-----------|--------|
| *(none)* | — | — | All phase files have analogs; workflow orchestrator is new but composes two existing services |

## Metadata

**Analog search scope:** `src/spcs/`, `src/spcs/services/`, `tests/unit/`, `tests/integration/`, `README.md`
**Files scanned:** 12 (cli, student_import, document_scan, mount_validator, completeness, services/__init__, 4 test files, conftest, README)
**Pattern extraction date:** 2026-06-23
