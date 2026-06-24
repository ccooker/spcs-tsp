---
phase: 07-admin-dashboard-shell
plan: 02
subsystem: api
tags: [fastapi, sqlalchemy, pytest, integration-tests, latest-run]

# Dependency graph
requires:
  - phase: 06-rest-api
    provides: ImportRunResponse, ScanRunResponse, run polling routes, POST import/scan
provides:
  - GET /api/v1/import-runs/latest for dashboard activity panel
  - GET /api/v1/scan-runs/latest for last-scan tile and activity panel
  - Integration test coverage for 404-on-empty and latest-run selection
affects: [07-admin-dashboard-shell, web dashboard frontend]

# Tech tracking
tech-stack:
  added: []
  patterns:
    - "Latest-run routes registered before /{run_id} to avoid path ambiguity"
    - "Single-row ORDER BY started_at DESC LIMIT 1 read queries"

key-files:
  created:
    - tests/integration/test_api_runs_latest.py
  modified:
    - src/spcs/api/routes/runs.py

key-decisions:
  - "Reuse existing ImportRunResponse and ScanRunResponse schemas (D-17) — no new DTOs"
  - "404 detail strings match D-16 frontend placeholder contract"

patterns-established:
  - "Latest-run endpoints: db.scalar(select(Model).order_by(desc(started_at)).limit(1))"

requirements-completed: [INFR-06]

# Metrics
duration: 18min
completed: 2026-06-24
status: complete
---

# Phase 07 Plan 02: Latest-Run API Endpoints Summary

**Read-only GET /import-runs/latest and /scan-runs/latest endpoints with D-16 404 contracts and integration tests for dashboard activity panel**

## Performance

- **Duration:** 18 min
- **Started:** 2026-06-24T23:36:00Z
- **Completed:** 2026-06-24T23:54:00Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments

- Added `get_latest_import_run` and `get_latest_scan_run` handlers on the runs router
- `/latest` routes precede `/{run_id}` routes to prevent FastAPI path capture of `"latest"` as an ID
- Empty tables return 404 with `"No import runs recorded"` / `"No scan runs recorded"` (D-16)
- Four integration tests cover empty-table 404 and post-operation latest-run selection
- All four integration tests pass in Docker Compose (Python 3.12, DATABASE_URL set)

## Task Commits

Each task was committed atomically:

1. **Task 1: Integration tests for latest-run endpoints (RED)** - `d15ac52` (test)
2. **Task 2: Latest import and scan run route handlers (GREEN)** - `ad524e8` (feat)
3. **Fix: 404 test isolation on populated DB** - `a27828f` (fix)

**Plan metadata:** `939c147` (docs: complete plan)

## Files Created/Modified

- `tests/integration/test_api_runs_latest.py` - Integration tests for latest-run 404 and 200 contracts
- `src/spcs/api/routes/runs.py` - `get_latest_import_run` and `get_latest_scan_run` route handlers

## Decisions Made

- Reused existing response schemas per D-17 — no new Pydantic models
- Copied poll helpers from `test_api_operations.py` with source reference comment (no shared helper module exists yet)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] 404 tests failed on populated development database**
- **Found during:** Task 2 verification (GREEN)
- **Issue:** `test_latest_*_404_when_empty` returned 200 when import/scan runs existed from prior dev activity
- **Fix:** Added `_clear_import_runs()` and `_clear_scan_runs()` helpers that delete dependent rows before asserting empty-table 404
- **Files modified:** `tests/integration/test_api_runs_latest.py`
- **Verification:** `docker compose exec app uv run pytest tests/integration/test_api_runs_latest.py -x -q` — 4 passed
- **Committed in:** `a27828f`

---

**Total deviations:** 1 auto-fixed (Rule 1)
**Impact on plan:** Test fix required for deterministic 404 assertions; no API contract change

## Issues Encountered

None beyond the populated-DB test isolation issue (auto-fixed above)

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Backend latest-run API ready for `web/src/lib/api.ts` `fetchLatestScanRun` and activity panel wiring (07-03+)
- OpenAPI `/docs` lists both latest routes under the `runs` tag

## Self-Check: PASSED

- FOUND: `tests/integration/test_api_runs_latest.py`
- FOUND: `src/spcs/api/routes/runs.py`
- FOUND: commit `d15ac52`
- FOUND: commit `ad524e8`
- FOUND: commit `a27828f`
- VERIFIED: 4/4 integration tests pass in Docker Compose

---
*Phase: 07-admin-dashboard-shell*
*Completed: 2026-06-24*
