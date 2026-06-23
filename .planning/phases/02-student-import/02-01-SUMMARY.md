---
phase: 02-student-import
plan: "01"
subsystem: api
tags: [typer, pydantic, csv, postgresql, sqlalchemy, pytest]

requires:
  - phase: 01-foundation
    provides: Student/StudentsStaging/ImportRun models, SessionLocal, Alembic schema
provides:
  - normalize_student_number() for 6-digit TEXT PK normalization
  - CANONICAL_HEADERS and StudentCsvRow Pydantic validation
  - StudentImportService happy-path staging → validate → upsert pipeline
  - spcs import students CLI with Rich summary table
  - data/templates/students_import_template.csv canonical template
affects: [02-student-import, 03-file-linking]

tech-stack:
  added: []
  patterns:
    - "TDD RED/GREEN gate: failing tests before implementation modules"
    - "Strict header gate before any staging insert (D-01/D-04)"
    - "Application-layer student_number normalization before DB write"

key-files:
  created:
    - src/spcs/services/student_number.py
    - src/spcs/schemas/student_csv.py
    - src/spcs/services/student_import.py
    - src/spcs/cli.py
    - data/templates/students_import_template.csv
    - tests/fixtures/csv/valid.csv
    - tests/unit/test_student_number.py
    - tests/unit/test_student_csv_schema.py
    - tests/integration/test_student_import.py
  modified:
    - pyproject.toml

key-decisions:
  - "Happy-path upsert sets all profile columns from staged values; blank-keep-existing deferred to Plan 02-02 per D-14"
  - "Header mismatch returns ImportResult with header_error flag and exit code 1 without staging rows"
  - "Audit log events deferred to Plan 02-03; import service commits transaction only"

patterns-established:
  - "Layered monolith: cli.py delegates to StudentImportService only"
  - "FERPA logging: import_id and student_number only in log lines"

requirements-completed: [STUD-01, STUD-04]

duration: 28min
completed: 2026-06-23
status: complete
---

# Phase 2 Plan 01: Student Import Vertical Slice Summary

**Typer `spcs import students` CLI with 6-digit student number normalization, strict CSV header gate, staging validation, and PostgreSQL upsert happy path**

## Performance

- **Duration:** 28 min
- **Started:** 2026-06-23T00:10:00Z
- **Completed:** 2026-06-23T00:38:00Z
- **Tasks:** 3
- **Files modified:** 12

## Accomplishments

- Admin can import a valid canonical-template CSV via `spcs import students` with normalized student numbers stored as TEXT
- Student number `11018` normalizes to `011018` (D-05) with digits-only and max-6-digit validation (D-06/D-07)
- Shipped `data/templates/students_import_template.csv` with exact canonical headers and example row (D-03)
- Integration test passes against Docker Compose stack with DATABASE_URL

## Task Commits

Each task was committed atomically:

1. **Task 1: Failing E2E test and normalization unit tests** - `8b2203b` (test)
2. **Task 2: Normalizer, CSV schema, and shipped template** - `2c75b5c` (feat)
3. **Task 3: Happy-path import service, CLI entry, integration green** - `fc410f6` (feat)

## Files Created/Modified

- `src/spcs/services/student_number.py` - Pure normalizer with zfill(6) and digit validation
- `src/spcs/schemas/student_csv.py` - CANONICAL_HEADERS, PLACEHOLDERS, StudentCsvRow validators
- `src/spcs/services/student_import.py` - Header gate, staging, validation, upsert orchestration
- `src/spcs/cli.py` - Typer nested `import students` command with Rich summary
- `data/templates/students_import_template.csv` - Admin-facing import template
- `pyproject.toml` - `[project.scripts] spcs = "spcs.cli:app"`
- `tests/fixtures/csv/valid.csv` - Two-row valid fixture including student 11018
- `tests/unit/test_student_number.py` - Normalization unit tests
- `tests/unit/test_student_csv_schema.py` - Pydantic row validation tests
- `tests/integration/test_student_import.py` - End-to-end import integration test

## Decisions Made

- Followed plan's happy-path scope: no duplicate detection, all-or-nothing failure, or audit events yet (Plans 02-02 and 02-03)
- Used direct column assignment on upsert rather than COALESCE blank-keep-existing (Plan 02-03 scope)
- Docker rebuild required for verification since compose volume mounts only `data/Student`

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- Host lacks `uv`; all pytest verification run via `docker compose exec app uv run pytest`
- Docker image rebuild needed after each task since source is COPY'd at build time (no app source volume mount)

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 02-02 can add full row validation pipeline (duplicates, placeholders, future DOB, all-or-nothing)
- Plan 02-03 can add audit events and blank-keep-existing upsert refinement
- Phase 3 file linking can reuse `normalize_student_number()` for filename matching

## Self-Check: PASSED

- All key files verified on disk
- Commits 8b2203b, 2c75b5c, fc410f6 found in git log
- Unit tests (7) and integration test (test_import_valid_csv) pass in Docker

---
*Phase: 02-student-import*
*Completed: 2026-06-23*
