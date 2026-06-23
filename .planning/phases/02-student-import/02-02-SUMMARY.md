---
phase: 02-student-import
plan: "02"
subsystem: api
tags: [typer, pydantic, csv, postgresql, sqlalchemy, pytest, rich]

requires:
  - phase: 02-student-import
    provides: StudentImportService happy path, StudentCsvRow schema, CLI Rich summary from Plan 02-01
provides:
  - Five validation-failure CSV fixtures (bad header, bad date, duplicate, placeholder, missing required)
  - In-batch duplicate quarantine with all conflicting rows flagged per D-13
  - All-or-nothing commit semantics — zero production upsert when any error per D-15
  - Row-level import_errors persisted with 1-based row_no and error_message
  - CLI header mismatch table, row error table, and import run ID for follow-up queries per D-16
affects: [02-student-import, 02-03]

tech-stack:
  added: []
  patterns:
    - "Pre-upsert duplicate detection groups normalized student_numbers before promotion"
    - "Validation failure path commits import_errors + failed import_run without students upsert"
    - "CLI renders separate Rich tables for metrics, header mismatch, and row errors"

key-files:
  created:
    - tests/fixtures/csv/bad_header.csv
    - tests/fixtures/csv/bad_date.csv
    - tests/fixtures/csv/duplicate.csv
    - tests/fixtures/csv/placeholder.csv
    - tests/fixtures/csv/missing_required.csv
    - tests/unit/test_student_import_service.py
  modified:
    - src/spcs/services/student_import.py
    - src/spcs/cli.py
    - tests/unit/test_student_csv_schema.py
    - tests/integration/test_student_import.py

key-decisions:
  - "Duplicate detection runs after row validation on normalized student_numbers; all members of a duplicate group receive errors citing conflicting row numbers"
  - "Header mismatch persists a single import_error at row 1 and exposes expected vs actual header lists in ImportResult for CLI display"
  - "Schema validators for ISO dates, Excel serial rejection, future DOB, and placeholders were already present from Plan 02-01 — Task 2 focused on duplicate detection and D-15 enforcement"

patterns-established:
  - "ImportResult carries expected_headers/actual_headers for header mismatch CLI rendering"
  - "Mocked SessionLocal unit tests assert session.execute (upsert) not called on any failure path"

requirements-completed: [STUD-02, STUD-05]

duration: 22min
completed: 2026-06-22
status: complete
---

# Phase 2 Plan 02: Row Validation and All-or-Nothing Import Summary

**Full CSV validation pipeline with in-batch duplicate quarantine, all-or-nothing commit, persistent import_errors, and Rich CLI error tables**

## Performance

- **Duration:** 22 min
- **Started:** 2026-06-22T12:00:00Z
- **Completed:** 2026-06-22T12:22:00Z
- **Tasks:** 3
- **Files modified:** 10

## Accomplishments

- Invalid CSV rows (bad dates, missing required fields, duplicates, header drift) are rejected with row-level error messages — never silently skipped
- In-batch duplicate student_numbers quarantine every conflicting row; zero students promoted when any error exists
- CLI shows import run ID, Accepted=0/Rejected=N/Updated=0 on failure, header mismatch table, and row-level error listing
- import_errors queryable by import_run ID; integration test verifies DB persistence and unchanged students count

## Task Commits

Each task was committed atomically:

1. **Task 1: Validation failure fixtures and unit tests** - `0b519d2` (test)
2. **Task 2: Full validation pipeline and all-or-nothing commit** - `3ed764e` (feat)
3. **Task 3: Rich error display and import_errors queryability** - `e0997dc` (feat)

## Files Created/Modified

- `tests/fixtures/csv/bad_header.csv` - Wrong column name (StudentID) for header gate test
- `tests/fixtures/csv/bad_date.csv` - MM/DD/YYYY and Excel serial date values
- `tests/fixtures/csv/duplicate.csv` - Two rows with same normalized student_number
- `tests/fixtures/csv/placeholder.csv` - N/A in optional class_name field
- `tests/fixtures/csv/missing_required.csv` - Blank full_name with valid student_number
- `tests/unit/test_student_import_service.py` - Mocked service tests for failure paths
- `tests/unit/test_student_csv_schema.py` - Extended D-10/D-11/D-12 schema tests
- `src/spcs/services/student_import.py` - Duplicate detection, header error import_error, ImportResult headers
- `src/spcs/cli.py` - Import run ID, header mismatch table, row error table
- `tests/integration/test_student_import.py` - test_import_summary_and_errors integration test

## Decisions Made

- Duplicate detection applied after per-row Pydantic validation on already-normalized student_numbers
- Header mismatch writes import_error at row 1 (header line) in addition to failed import_run record
- Leveraged existing StudentCsvRow validators from Plan 02-01 rather than re-implementing date/placeholder rules

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- Host lacks `uv`; all pytest verification run via `docker compose exec app uv run pytest`
- Docker image rebuild required after each task since source is COPY'd at build time
- TDD RED gate for `test_rejects_invalid_rows` already green because Plan 02-01 included basic validation/all-or-nothing path; duplicate test served as primary RED indicator before Task 2

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 02-03 can add audit events and blank-keep-existing upsert refinement (D-14)
- STUD-03 re-import upsert integration test still deferred to Plan 02-03 or later wave
- Phase 3 file linking can rely on validated, normalized student_numbers from import pipeline

## Self-Check: PASSED

- All key files verified on disk
- Commits 0b519d2, 3ed764e, e0997dc found in git log
- Unit tests (16) and integration test (test_import_summary_and_errors) pass in Docker

---
*Phase: 02-student-import*
*Completed: 2026-06-22*
