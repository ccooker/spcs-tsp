---
phase: 08-dashboard-features
plan: 01
subsystem: api
tags: [fastapi, postgresql, csv, pydantic, integration-tests]

requires:
  - phase: 06-rest-api
    provides: Student roster and checklist endpoints, CompletenessService
  - phase: 04-completeness-reporting
    provides: COHORT_SQL, completeness_status view, lowest-score-first sort

provides:
  - Server-side q/class/year/status roster filtering in SQL (D-11)
  - Six document presence booleans on roster items for matrix UI (UI-02)
  - GET /api/v1/students/meta for filter dropdown values
  - GET /api/v1/students/export.csv streaming CLI-parity CSV (UI-04, D-17–D-19)
  - StudentFilterParams shared between list and export routes

affects:
  - 08-dashboard-features frontend plans (matrix, students list, export pages)

tech-stack:
  added: []
  patterns:
    - "SQL pivot via integer MAX for PostgreSQL boolean aggregation"
    - "Static routes (/meta, /export.csv) registered before /{student_number}"
    - "Shared FilterParams dependency for list/export filter parity"

key-files:
  created: []
  modified:
    - src/spcs/services/completeness.py
    - src/spcs/schemas/api/students.py
    - src/spcs/api/routes/students.py
    - src/spcs/api/deps.py
    - tests/integration/test_api_students.py

key-decisions:
  - "Integer MAX pivot (CASE WHEN is_present THEN 1 ELSE 0) instead of MAX(boolean) — PostgreSQL has no MAX(bool)"
  - "StudentFilterParams dataclass + Depends() reused by list and export for D-17 filter parity"
  - "_sanitize_csv_cell prefixes =, +, -, @ with apostrophe for Excel CSV injection mitigation (T-08-02)"

patterns-established:
  - "DocumentPresence nested model on StudentListItem maps CohortRow doc_* fields"
  - "StreamingResponse + stdlib csv generator yields row-by-row for export.csv"

requirements-completed: [UI-02, UI-03, UI-04]

duration: 18min
completed: 2026-06-25
status: complete
---

# Phase 8 Plan 01: Backend Roster Extensions Summary

**Server-side roster filtering, six document presence booleans, meta dropdowns, and streaming CSV export matching CLI columns**

## Performance

- **Duration:** 18 min
- **Started:** 2026-06-25T04:17:00Z
- **Completed:** 2026-06-25T04:35:00Z
- **Tasks:** 3
- **Files modified:** 5

## Accomplishments

- Extended `CompletenessService.get_cohort()` with parameterized `q` and `status` SQL filters and six doc-type pivot columns
- Added `DocumentPresence` and `StudentRosterMeta` Pydantic models; roster JSON now includes nested `documents` object
- Implemented `/meta` and `/export.csv` routes before detail route with shared `StudentFilterParams` and CSV formula-injection sanitization
- Nine new integration tests; full `test_api_students.py` suite (13 tests) green in Docker

## Task Commits

Each task was committed atomically:

1. **Task 1: Integration tests for filters, document presence, and CSV export** - `f3bf3ed` (test)
2. **Task 2: Extend CompletenessService and Pydantic DTOs** - `0f4f077` (feat)
3. **Task 3: Student routes — list params, meta, export.csv, shared FilterParams** - `a2899ff` (feat)

## Files Created/Modified

- `src/spcs/services/completeness.py` - Extended COHORT_SQL pivot, q/status filters, get_roster_meta()
- `src/spcs/schemas/api/students.py` - DocumentPresence, StudentRosterMeta, documents on StudentListItem
- `src/spcs/api/deps.py` - StudentFilterParams and get_student_filter_params dependency
- `src/spcs/api/routes/students.py` - meta, export.csv routes, CSV generator, sanitization helper
- `tests/integration/test_api_students.py` - Nine new integration tests for filters, matrix booleans, export

## Decisions Made

- Used integer MAX pivot pattern because PostgreSQL rejects `MAX(boolean)` on `is_present` column
- Kept list pagination unchanged: filter full cohort in SQL, slice in Python (existing Phase 6 pattern)
- CSV export uses stdlib `csv` module with per-row buffer flush for StreamingResponse compatibility

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] PostgreSQL MAX(boolean) unsupported in pivot SQL**
- **Found during:** Task 2 (CompletenessService COHORT_SQL extension)
- **Issue:** `MAX(CASE WHEN cs.sort_order = N THEN cs.is_present END)` raised `function max(boolean) does not exist`
- **Fix:** Cast pivot to integer: `MAX(CASE WHEN ... THEN (CASE WHEN cs.is_present THEN 1 ELSE 0 END) END)`
- **Files modified:** src/spcs/services/completeness.py
- **Verification:** All 13 integration tests pass in Docker
- **Committed in:** 0f4f077

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** Required for SQL pivot correctness on PostgreSQL 17. No scope creep.

## Issues Encountered

- Local `uv` not on PATH; integration tests run via `docker compose exec app uv run pytest`
- Worktree isolation not active (executed on `spcs-dev` branch; base commit matched orchestrator expectation)

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Backend API contract ready for Phase 8 frontend: matrix can consume `documents` booleans, filter bar can use `q`/`status`/`meta`, export can hit `/export.csv`
- Frontend plans (08-02+) can proceed without additional backend changes for UI-02–UI-04

## Self-Check: PASSED

- FOUND: src/spcs/services/completeness.py
- FOUND: src/spcs/schemas/api/students.py
- FOUND: src/spcs/api/routes/students.py
- FOUND: src/spcs/api/deps.py
- FOUND: tests/integration/test_api_students.py
- FOUND: .planning/phases/08-dashboard-features/08-01-SUMMARY.md
- FOUND: f3bf3ed
- FOUND: 0f4f077
- FOUND: a2899ff

---
*Phase: 08-dashboard-features*
*Completed: 2026-06-25*
