---
phase: 06-rest-api
plan: 02
subsystem: api
tags: [fastapi, sqlalchemy, import, scan, mutex, async-handoff]

requires:
  - phase: 05-import-scan-workflow
    provides: ImportScanWorkflow orchestration and run audit tables
provides:
  - StudentImportService.begin_import_run / execute_import for 202 handoff
  - DocumentScanService.begin_scan_run / execute_scan with scan mutex
  - ScanAlreadyRunningError shared by CLI and API
  - ImportScanWorkflow.begin_workflow / execute_workflow with WorkflowBeginResult
affects:
  - 06-04-PLAN.md (POST operations and background threads)
  - cli.py scan mutex exit code 1

tech-stack:
  added: []
  patterns:
    - "begin/execute split on import and scan services for sync 202 run ID handoff"
    - "scan mutex via scan_runs.status='running' query in service layer"
    - "workflow acquires scan slot before import to avoid orphan import_runs"

key-files:
  created:
    - tests/unit/test_student_import_async.py
    - tests/unit/test_document_scan_async.py
  modified:
    - src/spcs/services/student_import.py
    - src/spcs/services/document_scan.py
    - src/spcs/services/import_scan_workflow.py
    - src/spcs/cli.py
    - tests/unit/test_import_scan_workflow.py

key-decisions:
  - "begin_import_run commits running row before CSV read; execute_import loads row by ID"
  - "Scan mutex enforced in begin_scan_run and execute_scan, not route layer only"
  - "begin_workflow calls begin_scan_run before begin_import_run to prevent orphan imports on 409"
  - "Failed import marks pre-allocated scan run status skipped in DB"

patterns-established:
  - "Pattern: run() = begin_*() + execute_*() for CLI backward compatibility"
  - "Pattern: WorkflowBeginResult carries both run IDs for combined workflow 202"

requirements-completed: [API-03]

duration: 30min
completed: 2026-06-24
status: complete
---

# Phase 6 Plan 02: Service Async Handoff Summary

**begin/execute split on import and scan services with shared scan mutex and workflow helpers for API 202 Accepted responses**

## Performance

- **Duration:** 30 min
- **Started:** 2026-06-24T05:26:00Z
- **Completed:** 2026-06-24T05:56:00Z
- **Tasks:** 3
- **Files modified:** 7

## Accomplishments

- `StudentImportService.begin_import_run` returns `import_run_id` before CSV parsing; `execute_import` runs the existing pipeline
- `DocumentScanService.begin_scan_run` / `execute_scan` with `ScanAlreadyRunningError` mutex on `scan_runs.status='running'`
- `ImportScanWorkflow.begin_workflow` / `execute_workflow` with `WorkflowBeginResult` for two run IDs (D-07)
- CLI `scan documents` maps `ScanAlreadyRunningError` to exit code 1 (D-08 parity)

## Task Commits

Each task was committed atomically:

1. **Task 1: StudentImportService begin/execute split** - `d82e850` (test), `863ef91` (feat)
2. **Task 2: DocumentScanService begin/execute and scan mutex** - `e16ea51` (test), `8172b09` (feat)
3. **Task 3: ImportScanWorkflow async orchestration helpers** - `2e5526f` (feat)

## Files Created/Modified

- `src/spcs/services/student_import.py` - begin_import_run, execute_import, run() wrapper
- `src/spcs/services/document_scan.py` - ScanAlreadyRunningError, begin_scan_run, execute_scan
- `src/spcs/services/import_scan_workflow.py` - WorkflowBeginResult, begin/execute workflow
- `src/spcs/cli.py` - ScanAlreadyRunningError → exit 1
- `tests/unit/test_student_import_async.py` - import handoff unit tests
- `tests/unit/test_document_scan_async.py` - scan mutex unit tests
- `tests/unit/test_import_scan_workflow.py` - updated mocks + mutex propagation test

## Decisions Made

- Scan mutex acquired before import in `begin_workflow` so 409 leaves no orphan `import_runs` row
- Pre-allocated scan run marked `skipped` in DB when import fails (Phase 5 D-05)
- `run()` on all three services remains thin begin+execute wrapper for CLI compatibility

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- Local Python 3.14 incompatible with project `requires-python`; unit tests verified via Docker with mounted `src/` and `tests/` volumes.

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Services ready for Plan 06-04 POST handlers (202 + background thread calling execute_*)
- Scan mutex and two-run-ID workflow semantics implemented at service layer
- No blockers for 06-03 read endpoints (independent wave)

## Self-Check: PASSED

- FOUND: `.planning/phases/06-rest-api/06-02-SUMMARY.md`
- FOUND: `src/spcs/services/student_import.py`
- FOUND: `src/spcs/services/document_scan.py`
- FOUND: `src/spcs/services/import_scan_workflow.py`
- FOUND: commits d82e850, 863ef91, e16ea51, 8172b09, 2e5526f

---
*Phase: 06-rest-api*
*Completed: 2026-06-24*
