---
phase: 04-completeness-operations
plan: "02"
subsystem: api
tags: [typer, rich, postgresql, completeness, cli, sqlalchemy]

requires:
  - phase: 04-completeness-operations
    plan: "01"
    provides: completeness_status view and per-student checklist service
provides:
  - CohortRow dataclass and CompletenessService.get_cohort with COHORT_SQL aggregation
  - spcs report roster CLI with --class and --year filters and Rich table
  - Integration coverage for cohort filter and sort behavior
affects:
  - 04-03-PLAN.md

tech-stack:
  added: []
  patterns:
    - "CTE student_scores with string_agg FILTER for missing type labels"
    - "CAST(:param AS VARCHAR) for psycopg NULL-safe optional SQL filters"
    - "Em-dash mapping for complete students in Python before CohortRow return"

key-files:
  created: []
  modified:
    - src/spcs/services/completeness.py
    - src/spcs/cli.py
    - tests/unit/test_completeness_service.py
    - tests/integration/test_completeness_report.py

key-decisions:
  - "Used report roster subcommand name per D-09/D-17 (shows all students, not incomplete-only)"
  - "CAST filter params to VARCHAR for psycopg ambiguous NULL parameter typing"
  - "Idempotent _ensure_document_link helper for repeatable integration test runs"

patterns-established:
  - "Cohort aggregation reads completeness_status view only — no filesystem access at report time"
  - "Rich _render_cohort_report mirrors checklist table column layout per D-08"

requirements-completed: [COMP-03]

duration: 30min
completed: 2026-06-23
status: complete
---

# Phase 4 Plan 02: Cohort Roster Report Summary

**Flat cohort completeness report via `get_cohort` aggregation and `spcs report roster` Rich table with class/year filters and lowest-score-first sort**

## Performance

- **Duration:** 30 min
- **Started:** 2026-06-23T23:55:00Z
- **Completed:** 2026-06-24T00:25:00Z
- **Tasks:** 3
- **Files modified:** 4

## Accomplishments

- Added `CohortRow`, `COHORT_SQL`, and `CompletenessService.get_cohort` with parameterized filters and ascending score sort
- Implemented `spcs report roster [--class] [--year]` with Rich table showing score, status, and human-readable missing types
- Unit and integration tests cover missing type enumeration, em-dash for complete students, filter/sort behavior, and never-scanned 0/6 rows

## Task Commits

Each task was committed atomically:

1. **Task 1: Failing cohort roster unit and integration tests** - `eae0912` (test)
2. **Task 2: Cohort aggregation service and spcs report roster CLI** - `9b602f8` (feat)
3. **Task 3: Full completeness integration wave verification** - `552270b` (fix)

**Plan metadata:** pending (docs commit follows)

## Files Created/Modified

- `src/spcs/services/completeness.py` - CohortRow, COHORT_SQL, get_cohort with em-dash mapping
- `src/spcs/cli.py` - report_roster command and _render_cohort_report Rich table
- `tests/unit/test_completeness_service.py` - Cohort unit tests with mocked SQL rows
- `tests/integration/test_completeness_report.py` - Cohort filter/sort integration test and idempotent fixtures

## Decisions Made

- Subcommand named `roster` (not `incomplete`) because D-09 shows all students with Complete/Incomplete status
- Empty roster exits 0 with guidance message per RESEARCH recommendation
- Complete students get em-dash in `missing_types` mapped in service layer before CLI render

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed psycopg ambiguous NULL filter parameters**
- **Found during:** Task 2 (integration test execution)
- **Issue:** `WHERE (:class_name IS NULL OR ...)` failed with AmbiguousParameter when both filters are None
- **Fix:** Added `CAST(:class_name AS VARCHAR)` and `CAST(:year AS VARCHAR)` in COHORT_SQL WHERE clause
- **Files modified:** src/spcs/services/completeness.py
- **Verification:** Integration test test_cohort_report_filters_and_sort passes
- **Committed in:** 9b602f8

**2. [Rule 1 - Bug] Fixed incorrect integration test assertion for partial student**
- **Found during:** Task 2 (integration test execution)
- **Issue:** Test asserted Academic in missing_types when Academic link was present
- **Fix:** Corrected assertions to exclude present types from missing_types
- **Files modified:** tests/integration/test_completeness_report.py
- **Committed in:** 9b602f8

**3. [Rule 3 - Blocking] Made integration test fixtures idempotent**
- **Found during:** Task 3 (full integration wave)
- **Issue:** Repeated test runs hit duplicate key on student_documents inserts
- **Fix:** Added _ensure_document_link and skip-existing logic in _link_all_document_types; applied across all integration tests
- **Files modified:** tests/integration/test_completeness_report.py
- **Verification:** All 3 integration and 5 unit completeness tests green on consecutive runs
- **Committed in:** 552270b

---

**Total deviations:** 3 auto-fixed (2 bugs, 1 blocking)
**Impact on plan:** All fixes required for correct SQL execution and reliable test reruns. No scope creep.

## Issues Encountered

- Docker app image requires rebuild after source changes (no bind mount); rebuilt before each verification run
- CLI smoke test confirmed multi-row roster table with score and status columns

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 04-03 can add README workflow documentation (OPS-01) referencing `spcs report roster`
- Cohort and per-student report commands both registered under `spcs report`

## Self-Check: PASSED

- Key files verified on disk
- Commits eae0912, 9b602f8, 552270b verified in git log

---
*Phase: 04-completeness-operations*
*Completed: 2026-06-23*
