---
phase: 06-rest-api
plan: 04
subsystem: api
tags: [fastapi, threading, pydantic, pytest, path-validation, async-202]

requires:
  - phase: 06-rest-api
    provides: "get_db, TEMPLATES_ROOT, StudentImportService begin/execute split from 06-01/06-02"
provides:
  - "POST /api/v1/import, /scan, /workflow/import-and-scan with 202 Accepted"
  - "GET /api/v1/import-runs/{id} and /scan-runs/{id} polling endpoints"
  - "resolve_import_path traversal guard under templates root"
  - "Integration tests for 202/poll/mutex/traversal"
affects: [07-admin-dashboard, phase-7-ui]

tech-stack:
  added: []
  patterns:
    - "daemon threading.Thread for async import/scan execution (not BackgroundTasks)"
    - "resolve_import_path with Path.resolve + is_relative_to guard"
    - "ScanAlreadyRunningError → HTTP 409 at route boundary"

key-files:
  created:
    - src/spcs/schemas/api/operations.py
    - src/spcs/schemas/api/runs.py
    - src/spcs/api/routes/operations.py
    - src/spcs/api/routes/runs.py
    - tests/unit/test_api_path_validation.py
    - tests/integration/test_api_operations.py
  modified:
    - src/spcs/api/deps.py
    - src/spcs/api/main.py

key-decisions:
  - "Import path validation uses is_relative_to on resolved paths; errors never leak absolute paths"
  - "Background work uses daemon threads calling service execute_* methods with own SessionLocal sessions"
  - "Integration tests reset orphaned running scan_runs rows between mutex/workflow tests"

patterns-established:
  - "Operations routes: sync def POST → begin_* sync → threading.Thread(daemon=True) for execute_*"
  - "Poll routes: db.get(ORM, id) with Depends(get_db) and from_attributes Pydantic responses"

requirements-completed: [API-03]

duration: 25min
completed: 2026-06-24
status: complete
---

# Phase 6 Plan 4: Operations & Polling Endpoints Summary

**Async 202 REST triggers for CSV import, document scan, and combined workflow with path traversal guard, scan mutex 409, and run status polling via daemon threads.**

## Performance

- **Duration:** 25 min
- **Started:** 2026-06-24T06:26:00Z
- **Completed:** 2026-06-24T06:51:00Z
- **Tasks:** 3
- **Files modified:** 8

## Accomplishments

- `resolve_import_path` validates mounted CSV paths under `/app/data/templates` with default `students.csv`
- POST import/scan/workflow return 202 immediately with run IDs; background threads call service `execute_*` methods
- GET import-runs and scan-runs endpoints expose ORM audit rows for client polling
- Unit and integration tests cover traversal 400, missing file 404, scan mutex 409, and workflow dual-ID response

## Task Commits

Each task was committed atomically:

1. **Task 1: Import path validation and operation schemas** - `b5bf751` (test), `4af1d4b` (feat)
2. **Task 2: Operations and runs routers with async 202 semantics** - `0308796` (feat)
3. **Task 3: Integration tests for operations, poll, mutex, and traversal** - `1c2d63e` (test)

**Plan metadata:** pending (docs commit)

## Files Created/Modified

- `src/spcs/api/deps.py` - Added `resolve_import_path` with traversal and missing-file guards
- `src/spcs/schemas/api/operations.py` - ImportRequest and 202 Accepted response DTOs
- `src/spcs/schemas/api/runs.py` - ImportRunResponse and ScanRunResponse with from_attributes
- `src/spcs/api/routes/operations.py` - POST import, scan, workflow with daemon thread execution
- `src/spcs/api/routes/runs.py` - GET import-runs/{id} and scan-runs/{id}
- `src/spcs/api/main.py` - Registered operations and runs routers under /api/v1
- `tests/unit/test_api_path_validation.py` - Path validation unit tests
- `tests/integration/test_api_operations.py` - 202/poll/mutex/traversal/workflow integration tests

## Decisions Made

- Used daemon threads per RESEARCH Pattern 2 instead of BackgroundTasks (D-05)
- Integration tests clear orphaned `scan_runs` rows stuck in `running` from prior runs to avoid mutex test flakiness

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Integration test isolation for scan mutex**
- **Found during:** Task 3 (Integration tests)
- **Issue:** Background scan threads from mutex test left `running` rows, causing subsequent tests to receive 409
- **Fix:** Added `_reset_stuck_running_scans()` helper to mark orphaned running rows as failed between tests
- **Files modified:** tests/integration/test_api_operations.py
- **Verification:** All 4 integration tests pass in Docker
- **Committed in:** 1c2d63e

---

**Total deviations:** 1 auto-fixed (1 bug/test isolation)
**Impact on plan:** Test hygiene only; production mutex behavior unchanged.

## Issues Encountered

- Plan verify script `app.routes` path iteration fails on FastAPI 0.138 `_IncludedRouter` wrappers; routes verified via OpenAPI paths instead

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- API-03 complete; Phase 6 all four plans executed
- Phase 7 dashboard can consume async operation triggers and poll endpoints
- Rebuild app container (`docker compose up --build`) to pick up new routes in running stack

## Self-Check: PASSED

- FOUND: src/spcs/api/routes/operations.py
- FOUND: src/spcs/api/routes/runs.py
- FOUND: tests/integration/test_api_operations.py
- FOUND: tests/unit/test_api_path_validation.py
- FOUND: b5bf751, 4af1d4b, 0308796, 1c2d63e

---
*Phase: 06-rest-api*
*Completed: 2026-06-24*
