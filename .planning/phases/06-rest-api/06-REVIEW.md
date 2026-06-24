---
phase: 06-rest-api
reviewed: 2026-06-24T12:00:00Z
depth: standard
files_reviewed: 22
files_reviewed_list:
  - src/spcs/api/main.py
  - src/spcs/api/deps.py
  - src/spcs/api/routes/health.py
  - src/spcs/api/routes/students.py
  - src/spcs/api/routes/operations.py
  - src/spcs/api/routes/runs.py
  - src/spcs/schemas/api/__init__.py
  - src/spcs/schemas/api/students.py
  - src/spcs/schemas/api/operations.py
  - src/spcs/schemas/api/runs.py
  - src/spcs/services/student_import.py
  - src/spcs/services/document_scan.py
  - src/spcs/services/import_scan_workflow.py
  - src/spcs/cli.py
  - tests/unit/test_api_path_validation.py
  - tests/unit/test_student_import_async.py
  - tests/unit/test_document_scan_async.py
  - tests/unit/test_import_scan_workflow.py
  - tests/integration/test_api_health.py
  - tests/integration/test_api_students.py
  - tests/integration/test_api_cli_parity.py
  - tests/integration/test_api_operations.py
findings:
  critical: 1
  warning: 5
  info: 2
  total: 8
status: issues_found
---

# Phase 6: Code Review Report

**Reviewed:** 2026-06-24T12:00:00Z
**Depth:** standard
**Files Reviewed:** 22
**Status:** issues_found

## Summary

Phase 6 delivers a well-structured FastAPI layer: versioned routers, sync handlers, path traversal guards, 202 Accepted operation triggers with daemon-thread execution, and poll endpoints over existing audit tables. Path validation (`resolve_import_path`) and the scan-mutex happy path are sound and covered by unit/integration tests.

The primary defect is **failure handling in background scan execution**: when `execute_scan` raises (notably `MountValidationError`) or any other unhandled exception, the `scan_runs` row stays `running` and the mutex never releases — subsequent `POST /scan` and workflow calls return **409** until manual DB cleanup. This is exacerbated by integration tests that paper over stuck rows via `_reset_stuck_running_scans()`. Secondary gaps include a mutex TOCTOU race, unhandled `ValueError` on invalid student numbers in the read API, and incomplete integration coverage for poll/failure/mutex edge cases.

## Critical Issues

### CR-01: Failed scans leave `scan_runs` stuck in `running`, deadlocking the mutex

**File:** `src/spcs/services/document_scan.py:90-104`, `src/spcs/services/import_scan_workflow.py:86-89`, `src/spcs/api/routes/operations.py:44-47`

**Issue:** `execute_scan` only sets `scan_run.status = "completed"` on the success path inside `_execute_scan`. There is no `failed` terminal state anywhere in the scan service. When `MountValidator.validate_or_raise()` fails at the start of `_execute_scan`, or any other exception propagates, the daemon thread exits silently and the pre-allocated row remains `status='running'`. `_scan_running()` then blocks all future scans with `ScanAlreadyRunningError` → HTTP 409. The workflow path catches `MountValidationError` but only returns `scan_error` in the in-memory result — it does not update the DB row. CLI `scan documents` avoids this because `MountValidationError` is caught synchronously before the process exits; async API threads have no equivalent guard.

**Fix:**
```python
# document_scan.py — wrap execute_scan body
def execute_scan(self, run_id: int) -> ScanResult:
    session = SessionLocal()
    try:
        running_id = session.scalar(
            select(ScanRun.id).where(ScanRun.status == "running").limit(1)
        )
        if running_id is not None and running_id != run_id:
            raise ScanAlreadyRunningError()
        scan_run = session.get(ScanRun, run_id)
        if scan_run is None:
            raise ValueError(f"scan run {run_id} not found")
        try:
            return self._execute_scan(session, scan_run)
        except Exception:
            session.rollback()
            scan_run = session.get(ScanRun, run_id)
            if scan_run is not None:
                scan_run.status = "failed"
                scan_run.completed_at = datetime.now(UTC)
                session.commit()
            raise
    finally:
        session.close()

# import_scan_workflow.py — also mark failed on mount error
except MountValidationError as exc:
    if scan_run_id is not None:
        _mark_scan_run_failed(scan_run_id)  # new helper mirroring _mark_scan_run_skipped
    return ImportScanResult(import_result=import_result, scan_error=str(exc))
```

## Warnings

### WR-01: Scan mutex check is non-atomic (TOCTOU race)

**File:** `src/spcs/services/document_scan.py:74-86`

**Issue:** `begin_scan_run` performs `SELECT … WHERE status='running'` and then `INSERT` in separate steps without row-level locking or a unique partial index. Two concurrent `POST /api/v1/scan` requests can both observe no running row and both commit a `running` scan, defeating D-08. `execute_scan`'s recheck only raises in-thread; it does not prevent duplicate running rows.

**Fix:** Use `SELECT … FOR UPDATE` on `scan_runs` inside a single transaction, or add a PostgreSQL partial unique index `UNIQUE (status) WHERE status = 'running'` (or an advisory lock keyed on a constant) so only one running row can exist.

### WR-02: Invalid `student_number` path param returns 500 instead of 4xx

**File:** `src/spcs/api/routes/students.py:35-42`

**Issue:** `get_student` catches only `StudentNotFoundError`. `CompletenessService.get_checklist` calls `normalize_student_number`, which raises `ValueError` for non-digit or >6-digit input. CLI `report student` handles this at lines 183–185; the API route does not, yielding an unhandled 500 for inputs like `/api/v1/students/abc` or `/api/v1/students/009999999`.

**Fix:**
```python
    try:
        header, checklist = CompletenessService().get_checklist(student_number)
    except StudentNotFoundError:
        raise HTTPException(status_code=404, detail="Student not found") from None
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
```

### WR-03: Background threads swallow unhandled exceptions with no logging

**File:** `src/spcs/api/routes/operations.py:29-32`, `44-47`, `66-71`

**Issue:** Daemon `threading.Thread` targets call `execute_*` directly. Uncaught exceptions are printed to stderr at best and never surfaced to clients; combined with CR-01, operators see perpetual `running` status on poll endpoints with no audit trail in application logs from the route layer.

**Fix:** Wrap thread targets in a small helper that logs exceptions and ensures run rows transition to `failed`:
```python
def _run_in_background(fn, *args, **kwargs) -> None:
    try:
        fn(*args, **kwargs)
    except Exception:
        logger.exception("background job failed")
        raise  # after run-failure marking inside service layer
```

### WR-04: `execute_import` has no failure terminal state for unexpected exceptions

**File:** `src/spcs/services/student_import.py:81-90`

**Issue:** Header/validation failures correctly set `status='failed'`, but I/O errors (`FileNotFoundError` if CSV deleted after 202), database errors, or other exceptions during `_execute_import` leave `import_runs.status='running'` indefinitely. Poll clients never observe completion.

**Fix:** Mirror the `execute_scan` try/except/finally pattern to set `import_run.status = 'failed'` and `completed_at` on any uncaught exception after the row exists.

### WR-05: Integration test coverage gaps for API-03 focus areas

**File:** `tests/integration/test_api_operations.py`

**Issue:** Tests cover import 202+poll, scan mutex happy path, traversal 400, and workflow dual IDs. Missing coverage for:
- `GET /api/v1/scan-runs/{id}` poll shape and completion
- `GET /api/v1/import-runs/{id}` and scan-runs 404
- Workflow `409` when scan mutex is held
- Scan/import failure paths leaving terminal `failed` status (would catch CR-01)
- Mutex release after scan completes (second `POST /scan` succeeds after first finishes)

The `_reset_stuck_running_scans()` helper masks CR-01 in CI rather than asserting scans always reach a terminal state.

**Fix:** Add integration tests that poll scan runs to `completed`/`failed`, assert workflow 409 under mutex, and remove broad DB cleanup in favor of waiting for terminal status or scoping cleanup to test-created run IDs only.

## Info

### IN-01: Absolute-path `path` values are not covered by unit tests

**File:** `src/spcs/api/deps.py:18-19`, `tests/unit/test_api_path_validation.py`

**Issue:** `TEMPLATES_ROOT / absolute_path` replaces the root (Python `pathlib` semantics). Code correctly rejects paths outside the templates root via `is_relative_to`, but no test exercises `"path": "/etc/passwd"` or an absolute path under templates.

**Fix:** Add unit tests for absolute in-root and absolute out-of-root paths to lock in behavior.

### IN-02: `WorkflowAcceptedResponse.scan_skipped` is always `false` at 202 time

**File:** `src/spcs/schemas/api/operations.py:28-34`, `src/spcs/api/routes/operations.py:72-75`

**Issue:** Schema documents `scan_skipped` but the route never sets it `true` on response (skip is determined only after background import fails). Not a bug if documented for poll-time semantics, but may confuse Phase 7 consumers expecting skip signal in the 202 body.

**Fix:** Document in OpenAPI description that `scan_skipped` is informational post-poll only, or omit from 202 schema until background work completes.

---

_Reviewed: 2026-06-24T12:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
