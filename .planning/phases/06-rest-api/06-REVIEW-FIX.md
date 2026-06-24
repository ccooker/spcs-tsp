---
phase: 06-rest-api
fixed_at: 2026-06-24T18:00:00Z
review_path: .planning/phases/06-rest-api/06-REVIEW.md
iteration: 1
findings_in_scope: 6
fixed: 6
skipped: 0
status: all_fixed
---

# Phase 6: Code Review Fix Report

**Fixed at:** 2026-06-24T18:00:00Z
**Source review:** `.planning/phases/06-rest-api/06-REVIEW.md`
**Iteration:** 1

**Summary:**
- Findings in scope: 6
- Fixed: 6
- Skipped: 0

## Fixed Issues

### CR-01: Failed scans leave `scan_runs` stuck in `running`, deadlocking the mutex

**Files modified:** `src/spcs/services/document_scan.py`, `src/spcs/services/import_scan_workflow.py`
**Commit:** a59d9c5
**Applied fix:** Wrapped `execute_scan` in try/except to mark `scan_runs.status='failed'` on any exception; added `_mark_scan_run_failed` helper; workflow path also marks failed on `MountValidationError`.

### WR-01: Scan mutex check is non-atomic (TOCTOU race)

**Files modified:** `src/spcs/services/document_scan.py`
**Commit:** 38c6669
**Applied fix:** Added `pg_advisory_xact_lock` in `begin_scan_run` so mutex check and insert run in one serialized transaction.

### WR-02: Invalid `student_number` path param returns 500 instead of 4xx

**Files modified:** `src/spcs/api/routes/students.py`
**Commit:** 9054883
**Applied fix:** Catch `ValueError` from `normalize_student_number` and return HTTP 422 with error detail.

### WR-03: Background threads swallow unhandled exceptions with no logging

**Files modified:** `src/spcs/api/routes/operations.py`
**Commit:** 508e9ed
**Applied fix:** Added `_run_in_background` wrapper that logs exceptions via `logger.exception` before re-raising; all three daemon threads use it.

### WR-04: `execute_import` has no failure terminal state for unexpected exceptions

**Files modified:** `src/spcs/services/student_import.py`
**Commit:** 4de2f4c
**Applied fix:** Mirror scan failure pattern — on uncaught exception after row exists, set `import_run.status='failed'` and `completed_at` when still `running`.

### WR-05: Integration test coverage gaps for API-03 focus areas

**Files modified:** `tests/integration/test_api_operations.py`
**Commit:** dd9a51c
**Applied fix:** Added poll helpers and tests for scan-run polling, 404 responses, workflow 409 under mutex, scan/import failure terminal states, mutex release after completion; removed local `_reset_stuck_running_scans` in favor of polling to terminal status.

---

_Fixed: 2026-06-24T18:00:00Z_
_Fixer: Claude (gsd-code-fixer)_
_Iteration: 1_
