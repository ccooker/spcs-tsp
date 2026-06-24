# Phase 5: Import-Scan Workflow - Research

**Researched:** 2026-06-23
**Domain:** CLI workflow orchestration — composing existing import/scan services
**Confidence:** HIGH

## Summary

Phase 5 is a **thin orchestration layer** over two fully implemented domain services. No new business rules, schema changes, or external packages are required. The deliverable is: (1) a shared `ImportScanWorkflow` service that calls `StudentImportService.run(path)` then conditionally `DocumentScanService.run()`, (2) a top-level Typer command `spcs import-and-scan <csv>`, and (3) a README restructure promoting the combo as the primary admin refresh path.

The existing CLI already encodes the failure semantics Phase 5 must inherit: `import students` exits 1 on header mismatch or rejected rows; `scan documents` exits 1 on `MountValidationError`; import commits independently before scan starts. The workflow service must mirror these policies so combo behavior is **observationally equivalent** to running the two commands sequentially — the success criterion for idempotency.

**Primary recommendation:** Add `src/spcs/services/import_scan_workflow.py` with `ImportScanWorkflow` + `ImportScanResult` dataclass; register `@app.command("import-and-scan")` in `cli.py` that delegates to the workflow and reuses `_render_summary` / `_render_scan_summary` verbatim; add unit tests for orchestration policy and one integration test proving combo ≡ sequential import+scan on DB state.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Command Naming & CLI Structure
- **D-01:** **Flat command** — `spcs import-and-scan <csv>` as a top-level Typer command (not nested under `workflow` or named `refresh`).
- **D-02:** **Required positional CSV path** — same argument pattern as `spcs import students <csv>`; no optional `--file` flag and no scan-only mode (use existing `spcs scan documents` for that).
- **D-03:** **Keep individual commands first-class** — `spcs import students` and `spcs scan documents` remain unchanged and fully supported for partial operations (re-scan without re-import, etc.).
- **D-04:** **Shared workflow service** — orchestration lives in a new service module (e.g., `ImportScanWorkflow`) that calls `StudentImportService.run()` then `DocumentScanService.run()`; Phase 6 API-03 will reuse this — not CLI-only inline chaining.

#### Failure & Exit Policy
- **D-05:** **Skip scan on import failure** — if import fails (header mismatch or any rejected rows), do not run scan; exit 1 immediately after rendering import summary/errors (matches current `import students` behavior extended to combo).
- **D-06:** **Import stays committed if scan fails** — import and scan are separate transactions (no rollback); on scan failure show import summary plus scan error, exit 1.
- **D-07:** **Exit 1 on either failure** — combined command exits 0 only when both import and scan succeed.
- **D-08:** **Missing-file warning non-blocking** — post-import warning about students with no matching files (Phase 2 D-08) does not block scan or cause exit 1; scan proceeds normally.

#### Combined Summary Output
- **D-09:** **Two sequential Rich tables** — reuse existing `_render_summary` and `_render_scan_summary` from `cli.py`; no unified "Refresh Summary" table.
- **D-10:** **Both run IDs shown** — display Import run ID and Scan run ID separately; no new workflow-level run ID or schema change.
- **D-11:** **Import failure output** — show import summary and row/header errors; omit scan section entirely.
- **D-12:** **Scan failure output** — show successful import summary first, then scan error message (admin must see import succeeded even when mount validation fails).

#### README Documentation
- **D-13:** **Combo as primary path** — README admin workflow leads with `spcs import-and-scan` as the recommended refresh command (ROADMAP success criterion 4).
- **D-14:** **Advanced subsection for individual commands** — document `spcs import students` and `spcs scan documents` under an "Advanced / step-by-step" section for partial operations.
- **D-15:** **Reports as step 2** — after combo refresh, README shows report commands (`spcs report roster`, `spcs report student`) as the next step.
- **D-16:** **Full docker compose exec example** — copy-paste example using existing template path pattern: `docker compose exec app uv run spcs import-and-scan /app/data/templates/students.csv`.

### Claude's Discretion
- Exact service module and class name (`workflow.py`, `ImportScanWorkflow`, return type).
- Typer registration pattern (top-level `@app.command` vs new Typer sub-app).
- Integration test scope: idempotency test comparing combo output/DB state vs sequential `import students` then `scan documents`.
- Whether workflow service adds a combined audit event or relies solely on existing per-operation audit entries.
- Exact README section headings and wording for primary vs advanced workflow.

### Deferred Ideas (OUT OF SCOPE)
None — discussion stayed within phase scope.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| ENH-01 | Admin can run import then scan in one CLI command (`spcs import-and-scan` or equivalent) | `ImportScanWorkflow` service + `@app.command("import-and-scan")` top-level Typer command; reuses existing services and renderers |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| CSV import orchestration | API / Backend (service layer) | CLI (presentation) | `StudentImportService` already owns import logic; workflow only sequences calls |
| Document scan orchestration | API / Backend (service layer) | CLI (presentation) | `DocumentScanService` owns scan; workflow triggers after successful import |
| Workflow sequencing & failure policy | API / Backend (`ImportScanWorkflow`) | CLI (exit codes, rendering) | D-04 requires shared orchestrator for Phase 6 API-03; CLI is thin handler |
| Combined summary display | CLI | — | Rich tables stay in `cli.py`; API will serialize dataclasses in Phase 6 |
| Admin documentation | Static docs (`README.md`) | — | OPS-01 workflow update; no runtime component |
| Idempotency guarantee | API / Backend (services) | Integration tests | Idempotency is property of import upsert + scan re-run, not workflow-specific logic |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| **typer** | 0.26.7 (project lock) | CLI command registration | Already used for `import`, `scan`, `report` groups [VERIFIED: pyproject.toml, pip index] |
| **rich** | 15.0.0 (transitive via typer) | Summary tables | `_render_summary` / `_render_scan_summary` already depend on Rich [VERIFIED: uv.lock] |
| **StudentImportService** | existing | CSV → students upsert | Phase 2 shipped; workflow calls `run(path)` |
| **DocumentScanService** | existing | Six-folder scan + link | Phase 3 shipped; workflow calls `run()` |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| **pytest** | ≥8.3 (dev) | Unit + integration tests | Existing test infrastructure |
| **unittest.mock** | stdlib | Workflow policy unit tests | Mock services to test skip-scan-on-failure without DB |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Shared `ImportScanWorkflow` service | Inline chaining in `cli.py` only | Violates D-04; Phase 6 API would duplicate orchestration |
| Nested `spcs workflow import-scan` | Flat `spcs import-and-scan` | User locked flat command (D-01); matches REQUIREMENTS.md wording |
| Unified summary table | Two sequential tables | User locked D-09; preserves familiarity with separate commands |

**Installation:** No new packages. Phase 5 uses existing project dependencies only.

**Version verification (2026-06-23):**
```bash
pip index versions typer   # 0.26.7 (latest)
# rich 15.0.0 — locked in uv.lock as typer transitive dependency
```

## Package Legitimacy Audit

> **No new external packages** are introduced in Phase 5. Orchestration uses existing in-repo services and already-approved dependencies.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| *(none new)* | — | — | — | — | — | N/A |

**Packages removed due to [SLOP] verdict:** none
**Packages flagged as suspicious [SUS]:** none (no installs planned)

Existing dependencies (`typer`, `rich`, `pytest`) remain unchanged from v1.0 — no install checkpoint required.

## Architecture Patterns

### System Architecture Diagram

```
Admin (docker compose exec)
        │
        ▼
┌───────────────────────────────────────┐
│  spcs import-and-scan <csv>           │  ← NEW top-level Typer command
│  (cli.py — thin handler)              │
└───────────────┬───────────────────────┘
                │ ImportScanWorkflow.run(path)
                ▼
┌───────────────────────────────────────┐
│  ImportScanWorkflow                   │  ← NEW orchestrator (services/)
│  1. StudentImportService.run(path)    │
│  2. if import OK → DocumentScanService.run() │
│  3. return ImportScanResult           │
└───────┬───────────────────┬───────────┘
        │                   │
        ▼                   ▼
┌───────────────┐   ┌───────────────────┐
│ ImportResult  │   │ ScanResult        │
│ (import_runs) │   │ (scan_runs,       │
│ students      │   │  student_documents│
│ audit_log)    │   │  scan_orphans)    │
└───────────────┘   └───────────────────┘
        │
        ▼
┌───────────────────────────────────────┐
│  CLI rendering (existing)             │
│  _render_summary(import_result)       │
│  _render_scan_summary(scan_result)    │  ← only if scan ran & succeeded
└───────────────────────────────────────┘
```

### Recommended Project Structure

```
src/spcs/
├── cli.py                          # MODIFY: add @app.command("import-and-scan")
├── services/
│   ├── student_import.py           # UNCHANGED
│   ├── document_scan.py            # UNCHANGED
│   └── import_scan_workflow.py     # NEW: ImportScanWorkflow, ImportScanResult
tests/
├── unit/
│   └── test_import_scan_workflow.py    # NEW: orchestration policy tests
└── integration/
    └── test_import_scan_workflow.py    # NEW: combo ≡ sequential equivalence
README.md                           # MODIFY: combo primary, advanced subsection
```

**Naming recommendation (planner discretion):** Use `import_scan_workflow.py` over generic `workflow.py` — clearer grep target and avoids collision when Phase 6 adds API workflow routes.

### Pattern 1: Shared Workflow Orchestrator (D-04)

**What:** A small service class sequences import then scan, encodes D-05–D-08 failure policy, and returns a typed result for CLI and future API.
**When to use:** Always for ENH-01 — never chain services inline in CLI only.

**Example:**
```python
# src/spcs/services/import_scan_workflow.py
from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from spcs.services.document_scan import DocumentScanService, ScanResult
from spcs.services.mount_validator import MountValidationError
from spcs.services.student_import import ImportResult, StudentImportService


@dataclass
class ImportScanResult:
    """Outcome of import-then-scan workflow."""

    import_result: ImportResult
    scan_result: ScanResult | None = None
    scan_skipped: bool = False
    scan_error: str | None = None

    @property
    def import_failed(self) -> bool:
        return self.import_result.rejected > 0 or self.import_result.header_error

    @property
    def succeeded(self) -> bool:
        return not self.import_failed and self.scan_result is not None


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
        import_result = self._import.run(csv_path)

        if import_result.rejected > 0 or import_result.header_error:
            return ImportScanResult(
                import_result=import_result,
                scan_skipped=True,
            )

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

### Pattern 2: Top-Level Typer Command with Hyphenated Name (D-01)

**What:** Register combo as `@app.command("import-and-scan")` on the root `app`, not under a sub-app.
**When to use:** D-01 locked flat command name.

Typer converts underscores in function names to dashes by default; explicit `"import-and-scan"` in the decorator is clearest [CITED: https://typer.tiangolo.com/tutorial/commands/name/].

**Example:**
```python
# src/spcs/cli.py — add alongside existing sub-app registrations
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

    assert result.scan_result is not None  # for type checker
    _render_scan_summary(result.scan_result)
```

**Do not modify** existing `import_students` or `scan_documents` handlers (D-03).

### Pattern 3: Observational Equivalence Testing (Success Criterion 3)

**What:** Integration test proves `ImportScanWorkflow.run(csv)` produces identical DB link state and equivalent metric counts as calling `StudentImportService.run(csv)` then `DocumentScanService.run()` sequentially on the same fixture environment.
**When to use:** Phase verification gate for idempotency claim.

**Approach:**
1. Copy `tests/fixtures/Student` to `tmp_path`; set `DATA_ROOT` via `monkeypatch`.
2. Run combo workflow; capture `(import_id, scan_run_id, link_pair_count, import metrics, scan metrics)`.
3. On fresh DB state (or isolated student subset), run sequential import then scan with same CSV.
4. Assert equivalent student rows, `StudentDocument` pair counts, and result dataclass fields match.

Reuse helpers from `tests/integration/test_document_scan.py`: `_copy_fixtures_to`, `_count_student_document_pairs`, `_ensure_student`.

### Pattern 4: Audit Events — Rely on Existing Per-Operation Entries

**What:** Do not add `workflow.import-and-scan` audit event in Phase 5 unless Phase 6 API needs a single correlation ID.
**When to use:** Default per discretion recommendation — import emits `import.started/completed/failed`; scan emits `scan.started/completed`; both already written post-commit.

**Rationale:** D-10 explicitly forbids workflow-level run ID. Existing audit trail is sufficient for ops debugging. Phase 6 can add workflow event if API UX requires it.

### Anti-Patterns to Avoid

- **Inline orchestration in CLI only:** Breaks D-04 and forces Phase 6 API to duplicate sequencing logic.
- **Unified summary table:** Violates D-09; admins expect familiar two-table output.
- **Rollback import on scan failure:** No cross-transaction infrastructure exists; violates D-06.
- **Running scan after import failure:** Wastes I/O and diverges from `import students` exit semantics (D-05).
- **New workflow run ID / schema migration:** Explicitly out of scope (D-10, phase boundary).
- **Modifying import/scan services:** Phase boundary — no new business logic.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| CSV import logic | Duplicate validation in workflow | `StudentImportService.run()` | 380+ lines of staging, upsert, audit already shipped |
| Document scan logic | Partial scan or folder subset | `DocumentScanService.run()` | Full six-folder walk, orphan persistence, stale link cleanup |
| Summary rendering | New combined Rich layout | `_render_summary`, `_render_scan_summary` | D-09 locks reuse; visual parity with separate commands |
| Mount validation | Pre-check in workflow | Let scan service raise `MountValidationError` | Same error path as `scan documents` |
| Exit code policy | Custom success/failure enum | Mirror existing `typer.Exit(code=1)` patterns | Consistent with Phase 2/3 CLI |

**Key insight:** Phase 5 is glue code. Any logic added beyond sequencing and failure gating will drift from individual commands and break idempotency guarantees.

## Common Pitfalls

### Pitfall 1: Scan Runs After Failed Import

**What goes wrong:** Workflow always calls scan even when import rejected rows; scan links files for students not updated; admin sees confusing dual failure output.
**Why it happens:** Copy-paste sequential calls without checking `ImportResult.rejected` / `header_error`.
**How to avoid:** Gate scan on `not import_failed` per D-05; return early with `scan_skipped=True`.
**Warning signs:** Integration test shows new `scan_runs` row after bad CSV import; combo output includes scan table on header mismatch.

### Pitfall 2: Import Rolled Back When Scan Fails

**What goes wrong:** Developer wraps both operations in one DB transaction or catches scan error and deletes imported students.
**Why it happens:** Misinterpretation of "atomic from user perspective" (PITFALLS.md ENH-01 checklist item).
**How to avoid:** Do not share sessions between services; each service commits independently (existing behavior). On scan failure, render import summary first (D-12).
**Warning signs:** Student count drops after mount validation failure; no `import_runs` row with `status='completed'` before scan error.

### Pitfall 3: Missing-File Warning Blocks Scan (D-08 Violation)

**What goes wrong:** Workflow treats `missing_file_count > 0` as failure and skips scan.
**Why it happens:** Conflating warning with error; `import students` only exits 1 on `rejected` or `header_error`.
**How to avoid:** Ignore `missing_file_count` for exit/scan gating; warning renders via existing `_render_summary`.
**Warning signs:** Combo exits 1 when import succeeds but files missing; scan table absent despite successful import.

### Pitfall 4: CLI-Only Orchestration (API Drift)

**What goes wrong:** Chaining in `cli.py` without service module; Phase 6 reimplements sequencing in FastAPI route.
**Why it happens:** Underestimating Phase 6 API-03 dependency on same workflow.
**How to avoid:** D-04 — `ImportScanWorkflow` in `services/`; CLI and future API both call `.run()`.
**Warning signs:** No new file under `services/`; orchestration logic only in `cli.py`.

### Pitfall 5: Terminology Mismatch in Summary (stale vs links_cleared)

**What goes wrong:** ROADMAP success criterion says "stale" counts; existing renderer shows "Links cleared" and "Links updated".
**Why it happens:** Domain term "stale links" maps to `ScanResult.links_cleared` in code, not a field named `stale`.
**How to avoid:** Do not rename renderer columns; reuse `_render_scan_summary` verbatim (D-09). Document mapping: stale = `links_cleared` + `links_updated`.
**Warning signs:** New column names in combo output differing from `scan documents` output.

### Pitfall 6: Breaking Individual Commands During Refactor

**What goes wrong:** Shared refactor changes `import_students` or `scan_documents` behavior.
**Why it happens:** Over-eager extraction of shared handler logic.
**How to avoid:** Add new command and service only; leave existing handlers untouched (D-03).
**Warning signs:** Diff touches `import_students`/`scan_documents` function bodies beyond imports.

## Code Examples

### Existing Import Exit Policy (must match combo)

```python
# Source: src/spcs/cli.py (lines 93-105)
@import_app.command("students")
def import_students(file: Annotated[Path, typer.Argument(...)]) -> None:
    service = StudentImportService()
    result = service.run(file)
    _render_summary(result)
    if result.rejected > 0 or result.header_error:
        raise typer.Exit(code=1)
```

### Existing Scan Error Handling (must match combo scan path)

```python
# Source: src/spcs/cli.py (lines 108-118)
@scan_app.command("documents")
def scan_documents() -> None:
    console = Console()
    service = DocumentScanService()
    try:
        result = service.run()
    except MountValidationError as exc:
        console.print(f"[red]Mount validation failed:[/red] {exc}")
        raise typer.Exit(code=1) from exc
    _render_scan_summary(result)
```

### Unit Test — Scan Skipped on Import Failure

```python
# Source: pattern from tests/unit/test_student_import_service.py mock style
from pathlib import Path
from unittest.mock import MagicMock

from spcs.services.import_scan_workflow import ImportScanWorkflow
from spcs.services.student_import import ImportResult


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

### README Primary Workflow Template (D-13, D-15, D-16)

```markdown
## Admin workflow (OPS-01)

**Recommended refresh** — import roster and scan document folders in one step:

```bash
docker compose up --build -d
docker compose exec app uv run spcs import-and-scan /app/data/templates/students.csv
```

**Review completeness** after refresh:

```bash
docker compose exec app uv run spcs report roster
docker compose exec app uv run spcs report student 11018
```

### Advanced / step-by-step

Use individual commands when you only need part of the refresh:

- Re-import roster without re-scan: `spcs import students <csv>`
- Re-scan after files changed on disk (no CSV): `spcs scan documents`
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Three-step import → scan → report (README OPS-01) | Combo import-and-scan as step 1; reports step 2 | Phase 5 | Reduces admin exec steps; individual commands remain |
| CLI-only entrypoints | Shared workflow service for CLI + future API | Phase 5–6 | API-03 reuses `ImportScanWorkflow` |
| `spcs workflow import-scan` (architecture draft) | Flat `spcs import-and-scan` | Discuss-phase D-01 | Matches REQUIREMENTS.md ENH-01 wording |

**Deprecated/outdated:**
- ARCHITECTURE.md line 82 references `spcs workflow import-scan` — superseded by D-01 flat command; update during implementation docs pass if desired, not blocking.

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Typer `@app.command("import-and-scan")` registers correctly alongside existing sub-apps without name collision | Pattern 2 | Command not discoverable in `--help`; mitigated by explicit decorator name [CITED: Typer docs] |
| A2 | No combined audit event is required for Phase 5 ops | Pattern 4 | Admin cannot correlate combo runs — mitigated by separate import_id + scan_run_id in output (D-10) |
| A3 | `ImportScanWorkflow.run()` needs no DB session injection — services manage own sessions | Pattern 1 | Test mocking harder — existing service pattern already uses internal SessionLocal |

**If A1–A3 hold:** No user confirmation needed before execution.

## Open Questions (RESOLVED)

1. **Should `import-and-scan --help` docstring mention report commands?**
   - What we know: README covers full workflow (D-15); Typer docstrings are brief elsewhere.
   - What's unclear: Whether one-line "then run report roster" in docstring adds value.
   - Recommendation: Keep docstring focused on import+scan; README is canonical ops doc.
   - **RESOLVED:** Keep docstring focused on import+scan only; README is canonical ops doc per D-15.

2. **Integration test isolation strategy for combo ≡ sequential comparison**
   - What we know: Existing integration tests use live Docker DB with `@pytest.mark.integration`.
   - What's unclear: Whether to compare on shared DB state vs. isolated student subset.
   - Recommendation: Use fixture student numbers + `tmp_path` DATA_ROOT copy (same as `test_scan_idempotent`); compare link pair counts and result metrics, not full DB snapshot.
   - **RESOLVED:** Use fixture student numbers + `tmp_path` DATA_ROOT copy; compare link pair counts and result metrics (not full DB snapshot).

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.12 | Project runtime | ✓ (3.14 local; 3.12 in Docker) | 3.12 in container | Use Docker for CI-parity |
| Docker | Integration tests, admin workflow | ✓ | 29.3.1 | Required for integration markers |
| PostgreSQL (compose) | Import/scan persistence | ✓ (when stack up) | 17 | `pytest.skip` without DATABASE_URL |
| DATA_ROOT mount | Scan step | ✓ (fixtures / tmp_path) | — | `monkeypatch.setenv("DATA_ROOT", ...)` in tests |
| uv | Docker exec commands | ✓ (in container) | — | README examples use `uv run spcs` |

**Missing dependencies with no fallback:**
- None for Phase 5 scope (orchestration + docs).

**Missing dependencies with fallback:**
- Local Python 3.14 vs project 3.12 constraint — run tests in Docker app container.

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest ≥8.3 |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `pytest tests/unit/test_import_scan_workflow.py -x` |
| Full suite command | `pytest tests/ -x` |
| Integration command | `docker compose exec -T app uv run pytest tests/integration/test_import_scan_workflow.py -x -m integration` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| ENH-01 | Single command runs import then scan | integration | `pytest tests/integration/test_import_scan_workflow.py::test_combo_import_then_scan -x -m integration` | ❌ Wave 0 |
| ENH-01 | Combo exits 0 only when both succeed | unit | `pytest tests/unit/test_import_scan_workflow.py::test_workflow_success_path -x` | ❌ Wave 0 |
| ENH-01 | Import failure omits scan (D-05, D-11) | unit | `pytest tests/unit/test_import_scan_workflow.py::test_workflow_skips_scan_on_header_error -x` | ❌ Wave 0 |
| ENH-01 | Rejected rows skip scan (D-05) | unit | `pytest tests/unit/test_import_scan_workflow.py::test_workflow_skips_scan_on_rejected_rows -x` | ❌ Wave 0 |
| ENH-01 | Scan failure preserves import (D-06, D-12) | unit | `pytest tests/unit/test_import_scan_workflow.py::test_workflow_returns_scan_error_after_successful_import -x` | ❌ Wave 0 |
| ENH-01 | Combo ≡ sequential import+scan (idempotency) | integration | `pytest tests/integration/test_import_scan_workflow.py::test_combo_equivalent_to_sequential -x -m integration` | ❌ Wave 0 |
| ENH-01 | Combined summary shows import + scan counts | integration | Assert `ImportResult` + `ScanResult` fields in combo test | ❌ Wave 0 |
| ENH-01 | README documents combo as primary path | manual/doc | Grep README for `import-and-scan` in Admin workflow section | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `pytest tests/unit/test_import_scan_workflow.py -x`
- **Per wave merge:** `pytest tests/unit/ tests/integration/test_import_scan_workflow.py -x -m integration` (with stack up)
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps

- [ ] `tests/unit/test_import_scan_workflow.py` — orchestration policy (skip scan, scan error, success path)
- [ ] `tests/integration/test_import_scan_workflow.py` — combo end-to-end + equivalence to sequential
- [ ] `src/spcs/services/import_scan_workflow.py` — workflow service under test
- [ ] Optional: `typer.testing.CliRunner` test for exit codes — not used elsewhere in repo; unit tests on workflow service are sufficient unless planner wants CLI-level coverage

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Internal CLI; no auth in v2.0 |
| V3 Session Management | no | Stateless CLI invocations |
| V4 Access Control | no | Trusted network; RBAC deferred (ENH-04) |
| V5 Input Validation | yes | Typer `Path` argument: `exists=True`, `file_okay=True`, `dir_okay=False`, `readable=True` — same as `import students` |
| V6 Cryptography | no | No secrets in workflow |

### Known Threat Patterns for CLI Orchestration

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Arbitrary file read via CSV path | Information disclosure | Typer validates path exists/readable; no path traversal beyond user-supplied arg |
| Partial failure state confusion | Repudiation | Separate import/scan audit events + both run IDs in output (D-10) |
| Import committed despite scan failure | Integrity (data consistency) | Documented behavior (D-06); admin re-runs scan only via `spcs scan documents` |

No new attack surface beyond existing import and scan commands.

## Project Constraints (from .cursor/rules/)

No `.cursor/rules/` directory found in repository. No project-specific rule directives beyond user rules and GSD workflow config.

## Sources

### Primary (HIGH confidence)
- `src/spcs/cli.py` — existing Typer structure, renderers, exit codes
- `src/spcs/services/student_import.py` — `ImportResult`, commit boundaries, D-08 missing-file warning
- `src/spcs/services/document_scan.py` — `ScanResult`, `MountValidationError` propagation point
- `.planning/phases/05-import-scan-workflow/05-CONTEXT.md` — locked decisions D-01–D-16
- `.planning/research/ARCHITECTURE.md` — Pattern 6 workflow composition
- `tests/integration/test_student_import.py`, `tests/integration/test_document_scan.py` — integration test patterns

### Secondary (MEDIUM confidence)
- [Typer: Custom Command Name](https://typer.tiangolo.com/tutorial/commands/name/) — hyphenated command registration
- `.planning/research/PITFALLS.md` — ENH-01 atomic-from-user-perspective guidance
- `.planning/research/FEATURES.md` — shared `ImportScanWorkflow` for CLI + API-03

### Tertiary (LOW confidence)
- None requiring validation — phase scope fully determined by shipped codebase + CONTEXT.md

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — no new packages; existing services fully implement domain logic
- Architecture: HIGH — Pattern 6 from project research matches shipped code structure
- Pitfalls: HIGH — failure policies explicitly locked in CONTEXT.md; mirrored in existing CLI

**Research date:** 2026-06-23
**Valid until:** 2026-07-23 (stable orchestration over shipped services)
