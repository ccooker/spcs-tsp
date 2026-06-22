---
phase: 01-foundation
plan: "02"
subsystem: database
tags: [sqlalchemy, alembic, postgresql, jsonb, migrations]

requires:
  - phase: 01-foundation
    provides: "Python project scaffold, Settings, SQLAlchemy base and session from Plan 01-01"
provides:
  - "Eight SQLAlchemy 2.0 models for full v1 schema"
  - "Alembic revisions 001 (DDL) and 002 (document_types seed)"
  - "audit_log table with JSONB details column (OPS-02)"
affects: [01-03, 01-04, phase-2-import, phase-3-scan]

tech-stack:
  added: [alembic migrations, sqlalchemy mapped models]
  patterns: ["Alembic-only DDL", "TEXT student_number PK", "bulk_insert seed migration"]

key-files:
  created:
    - src/spcs/models/students.py
    - src/spcs/models/document_types.py
    - src/spcs/models/student_documents.py
    - src/spcs/models/import_runs.py
    - src/spcs/models/students_staging.py
    - src/spcs/models/import_errors.py
    - src/spcs/models/scan_runs.py
    - src/spcs/models/audit_log.py
    - alembic.ini
    - alembic/env.py
    - alembic/versions/001_initial_schema.py
    - alembic/versions/002_seed_document_types.py
  modified:
    - src/spcs/models/__init__.py

key-decisions:
  - "Integer PK tables use autoincrement Identity in migration 001 for bulk_insert compatibility"
  - "Deferred-use columns nullable per RESEARCH Open Questions — only students.student_number NOT NULL"

patterns-established:
  - "Alembic env.py reads DATABASE_URL from pydantic Settings"
  - "Document type seed via op.bulk_insert in revision 002 with regex filename patterns"

requirements-completed: [OPS-02]

duration: 25min
completed: 2026-06-22
status: complete
---

# Phase 1 Plan 02: Schema and Migrations Summary

**Full v1 PostgreSQL schema as SQLAlchemy models plus Alembic revisions 001–002 with six seeded document types and JSONB audit_log**

## Performance

- **Duration:** 25 min
- **Started:** 2026-06-22T00:00:00Z
- **Completed:** 2026-06-22T00:25:00Z
- **Tasks:** 3
- **Files modified:** 20

## Accomplishments

- Eight SQLAlchemy 2.0 mapped models covering students, documents, import/scan staging, and audit_log
- `students.student_number` as TEXT primary key preserving leading zeros (D-08)
- `student_documents.relative_path` TEXT with UNIQUE (student_number, document_type_id) (D-09)
- Alembic revision 001 creates all eight tables; revision 002 seeds six document_types per D-07
- `audit_log.details` JSONB column ready for structured startup events (OPS-02, D-19)

## Task Commits

Each task was committed atomically:

1. **Task 1: SQLAlchemy models for all v1 tables** - `485c3f0` (feat)
2. **Task 2: Alembic project and migrations 001–002** - `8aa34a4` (feat)
3. **Task 3: Verify migration revision chain integrity** - `be9ed20` (chore)

**Plan metadata:** pending (docs commit for SUMMARY)

## Files Created/Modified

- `src/spcs/models/*.py` - Eight mapped models exported from `__init__.py`
- `alembic/env.py` - Settings-driven DATABASE_URL and `Base.metadata` target
- `alembic/versions/001_initial_schema.py` - Full v1 DDL including audit_log JSONB
- `alembic/versions/002_seed_document_types.py` - Six document type seed rows
- `alembic.ini` - Alembic project configuration

## Decisions Made

- Added `sa.Identity()` on integer PK columns in migration 001 so revision 002 `bulk_insert` auto-assigns document_type IDs
- Nullable profile and staging columns per resolved Open Questions — import NOT NULL enforcement deferred to Phase 2

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 2 - Missing Critical] Integer PK autoincrement for document_types seed**
- **Found during:** Task 2 (Alembic migrations)
- **Issue:** Migration 001 created integer PKs without Identity/serial; bulk_insert in 002 would fail without auto-generated IDs
- **Fix:** Added `sa.Identity()` to all integer PK columns in 001; added `autoincrement=True` on corresponding models
- **Files modified:** `alembic/versions/001_initial_schema.py`, model files with integer PKs
- **Verification:** `alembic_ok` script directory check passes; history shows 001 -> 002 (head)
- **Committed in:** `8aa34a4`

---

**Total deviations:** 1 auto-fixed (1 missing critical)
**Impact on plan:** Required for seed migration correctness. No scope creep.

## Issues Encountered

- `uv` not on PATH — used `python -m uv` with alternate `.venv-win` due to broken `.venv/lib64` symlink on Windows
- Plan verify `findstr` for `001_initial_schema` filenames does not match default `alembic history` output (shows revision IDs); chain verified manually as `001 -> 002 (head)`

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Schema artifacts ready for integration tests in Plan 01-03 (`alembic upgrade head` against Postgres)
- Bootstrap entrypoint wiring and runtime migration in Plan 01-04
- No entrypoint or bootstrap changes in this plan (per D-10 scope split)

## Self-Check: PASSED

- FOUND: src/spcs/models/students.py
- FOUND: alembic/versions/001_initial_schema.py
- FOUND: alembic/versions/002_seed_document_types.py
- FOUND: alembic/env.py
- FOUND: commit 485c3f0
- FOUND: commit 8aa34a4
- FOUND: commit be9ed20

---
*Phase: 01-foundation*
*Completed: 2026-06-22*
