---
phase: 02-student-import
plan: "03"
subsystem: api
tags: [typer, csv, postgresql, sqlalchemy, pytest, rich, audit, upsert]

requires:
  - phase: 02-student-import
    provides: StudentImportService validation pipeline, CLI Rich summary, import_errors from Plans 02-01/02-02
provides:
  - COALESCE blank-keep-existing upsert on re-import per D-14
  - import.started/completed/failed audit_log events after transaction commit
  - Post-import file sanity warning with missing_file_count per D-08
  - Re-import integration tests for STUD-03 upsert semantics
affects: [03-file-linking, 04-completeness]

tech-stack:
  added: []
  patterns:
    - "postgresql insert on_conflict_do_update with func.coalesce(excluded, existing) for optional profile columns"
    - "Audit lifecycle via fresh SessionLocal after import transaction commit (Pitfall 6)"
    - "Post-import read-only DATA_ROOT probe using MountValidator.DEFAULT_FOLDERS scan depths"

key-files:
  created:
    - tests/fixtures/csv/reimport_update.csv
    - tests/fixtures/csv/reimport_blank.csv
  modified:
    - src/spcs/services/student_import.py
    - src/spcs/cli.py
    - tests/integration/test_student_import.py

key-decisions:
  - "Early commit of import_run before pipeline work enables import.started audit event without mid-transaction log_event"
  - "File sanity check skips gracefully with logged warning when DATA_ROOT missing or not a directory"
  - "Picture folder uses recursive rglob for jpg/JPG; PDF folders use flat prefix+student_number.pdf paths"

patterns-established:
  - "ImportResult.missing_file_count consumed by CLI for non-blocking D-08 warning"
  - "count_students_without_files probes only under settings.data_root resolved Path"

requirements-completed: [STUD-01, STUD-03, STUD-05]

duration: 28min
completed: 2026-06-22
status: complete
---

# Phase 2 Plan 03: Re-Import Upsert and Audit Summary

**COALESCE blank-keep-existing upsert with import lifecycle audit events and post-import file sanity warning via Rich CLI**

## Performance

- **Duration:** 28 min
- **Started:** 2026-06-22T14:00:00Z
- **Completed:** 2026-06-22T14:28:00Z
- **Tasks:** 3
- **Files modified:** 5

## Accomplishments

- Re-importing the same student_number updates provided fields without creating duplicate rows; blank optional fields preserve existing DB values (D-14)
- import.started, import.completed, and import.failed audit events written via fresh session after each import transaction commit
- CLI summary shows Accepted/Created/Updated/Rejected counts plus yellow warning when imported students have no matching files in any document folder (D-08)
- Integration tests verify upsert counts, blank-keep-existing, and full student import suite (24 tests) pass in Docker

## Task Commits

Each task was committed atomically:

1. **Task 1: Re-import integration tests and fixtures (STUD-03)** - `aec4637` (test)
2. **Task 2: Blank-keep-existing upsert, counts, and audit events (D-14, STUD-03)** - `a324be3` (feat)
3. **Task 3: Post-import file sanity warning and complete summary (D-08, STUD-05)** - `66468ce` (feat)

## Files Created/Modified

- `tests/fixtures/csv/reimport_update.csv` - Same student 11018 with updated full_name and class_name
- `tests/fixtures/csv/reimport_blank.csv` - Same student with blank class_name and year for D-14 test
- `src/spcs/services/student_import.py` - COALESCE upsert, audit events, count_students_without_files, missing_file_count
- `src/spcs/cli.py` - Yellow Rich warning when missing_file_count > 0
- `tests/integration/test_student_import.py` - test_reimport_upserts, test_reimport_blank_keeps_existing, resilient valid.csv test

## Decisions Made

- Committed import_run immediately after creation so import.started can log without calling log_event inside the main uncommitted transaction
- File sanity check uses DEFAULT_FOLDERS with recursive Picture jpg/JPG glob and flat PDF prefix patterns per RESEARCH
- test_import_valid_csv asserts student presence and accepted count rather than strict count delta for shared integration DB

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 1 - Bug] Fixed test_import_valid_csv for shared DB re-import state**
- **Found during:** Task 3 (full suite verification)
- **Issue:** test_import_valid_csv assumed count_before + 2 on every run; upsert on re-run left count unchanged causing false failure
- **Fix:** Assert accepted == 2 and both students exist with correct normalized IDs instead of strict count increase
- **Files modified:** tests/integration/test_student_import.py
- **Verification:** Full 24-test suite passes in Docker
- **Committed in:** 66468ce (Task 3 commit)

---

**Total deviations:** 1 auto-fixed (1 bug)
**Impact on plan:** Test fix required for reliable integration verification; no production behavior change.

## Issues Encountered

- Host lacks `uv`; all pytest verification run via `docker compose exec app uv run pytest`
- Docker image rebuild required after each task since source is COPY'd at build time
- TDD RED gate: test_reimport_upserts passed before COALESCE; test_reimport_blank_keeps_existing served as RED indicator (same pattern as Plan 02-02)

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 2 complete: all STUD-01 through STUD-05 requirements delivered across Plans 02-01/02/02/03
- Phase 3 file linking can consume normalized student_numbers and reuse DEFAULT_FOLDERS scan patterns
- Post-import file sanity warning provides soft bridge until full scan/link pipeline

## Self-Check: PASSED

- FOUND: tests/fixtures/csv/reimport_update.csv
- FOUND: tests/fixtures/csv/reimport_blank.csv
- FOUND: src/spcs/services/student_import.py
- FOUND: src/spcs/cli.py
- FOUND: tests/integration/test_student_import.py
- FOUND: aec4637, a324be3, 66468ce in git log
- Full test suite: 24 passed in Docker

---
*Phase: 02-student-import*
*Completed: 2026-06-22*
