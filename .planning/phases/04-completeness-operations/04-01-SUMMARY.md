---
phase: 04-completeness-operations
plan: "01"
subsystem: database
tags: [postgresql, alembic, typer, rich, completeness, cli]

requires:
  - phase: 03-file-discovery-linking
    provides: student_documents link rows and scan CLI for prerequisite data
provides:
  - completeness_status PostgreSQL view with six present/missing rows per student
  - CompletenessService with per-student checklist query
  - spcs report student CLI command with Rich checklist table
affects:
  - 04-02-PLAN.md
  - 04-03-PLAN.md

tech-stack:
  added: []
  patterns:
    - "Alembic op.execute CREATE VIEW for query-time completeness derivation"
    - "Parameterized text() queries against completeness_status view"
    - "Typer report sub-app mirroring import/scan registration"

key-files:
  created:
    - alembic/versions/004_completeness_status.py
    - src/spcs/services/completeness.py
    - tests/unit/test_completeness_service.py
    - tests/integration/test_completeness_report.py
  modified:
    - src/spcs/cli.py

key-decisions:
  - "StudentNotFoundError with exit 1 for unknown student numbers per RESEARCH A3"
  - "Checklist path column shows MISSING when is_present false per D-16"
  - "No audit_log events for read-only report commands per D-18"

patterns-established:
  - "CompletenessService SessionLocal lifecycle matching DocumentScanService"
  - "Rich _render_student_checklist with Present/Missing status styling"

requirements-completed: [COMP-01, COMP-02, COMP-04]

duration: 25min
completed: 2026-06-23
status: complete
---

# Phase 4 Plan 01: Completeness View and Checklist CLI Summary

**PostgreSQL completeness_status view with six explicit present/missing rows per student and `spcs report student` Rich checklist CLI**

## Performance

- **Duration:** 25 min
- **Started:** 2026-06-23T23:50:00Z
- **Completed:** 2026-06-23T00:15:00Z
- **Tasks:** 3
- **Files modified:** 5

## Accomplishments

- Created `completeness_status` view via migration 004 — CROSS JOIN students × required document_types with LEFT JOIN student_documents
- Implemented `CompletenessService.get_checklist` with `StudentHeader`, `ChecklistRow`, and `StudentNotFoundError`
- Added `spcs report student {number}` under new `report` Typer group with six-row checklist table
- Integration tests verify never-scanned (all missing), partial links, and MISSING path labels

## Task Commits

Each task was committed atomically:

1. **Task 1: Failing view and checklist tests (Wave 0)** - `af77908` (test)
2. **Task 2: completeness_status view, CompletenessService checklist, report student CLI** - `a895697` (feat)
3. **Task 3: Apply migration 004 and verify view + checklist integration** - verification only (no file changes; migration applied to live DB)

**Plan metadata:** pending (docs commit follows)

## Files Created/Modified

- `alembic/versions/004_completeness_status.py` - Creates completeness_status view with is_present boolean
- `src/spcs/services/completeness.py` - Read-only checklist service and dataclasses
- `src/spcs/cli.py` - report_app registration and report student command
- `tests/unit/test_completeness_service.py` - MISSING label and unknown student unit tests
- `tests/integration/test_completeness_report.py` - View six-row and checklist path integration tests

## Decisions Made

- Used `StudentNotFoundError(LookupError)` raised when student row absent — CLI exits 1 with clear message
- Path column logic: present rows show stored `relative_path`; missing rows show literal `MISSING` per D-16
- No filesystem resolution at report time — DB view only per D-01/D-02

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- Docker app image requires rebuild after source changes (no bind mount for `/app`); rebuilt container before each test run
- Task 3 produced no git commit — migration apply is runtime-only against Compose Postgres

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Plan 04-02 can build cohort roster report on top of `completeness_status` view
- View and per-student checklist CLI ready for cohort aggregation and README workflow docs in later plans

## Self-Check: PASSED

- All key files verified on disk
- Commits af77908 and a895697 verified in git log

---
*Phase: 04-completeness-operations*
*Completed: 2026-06-23*
