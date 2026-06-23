---
phase: 03-file-discovery-linking
plan: "02"
subsystem: api
tags: [python, sqlalchemy, alembic, pytest, document-scan, orphans]

requires:
  - phase: 03-file-discovery-linking
    provides: filename_matcher module and fixture tree from Plan 03-01
provides:
  - scan_orphans table and ScanOrphan ORM model (migration 003)
  - DocumentScanService first-scan path with link upsert and orphan snapshot
  - Integration tests proving link + orphan persistence
affects: [03-file-discovery-linking]

tech-stack:
  added: []
  patterns:
    - "PostgreSQL upsert on uq_student_document for link persistence"
    - "Orphan snapshot replace per scan_run_id (DELETE then bulk INSERT)"
    - "Post-commit audit for scan lifecycle and duplicate skips (Pitfall 6)"

key-files:
  created:
    - alembic/versions/003_scan_orphans.py
    - src/spcs/models/scan_orphans.py
    - src/spcs/services/document_scan.py
    - tests/integration/test_document_scan.py
  modified:
    - src/spcs/models/__init__.py
    - alembic/env.py
    - tests/integration/test_migrations.py

key-decisions:
  - "links_cleared/links_updated live in ScanResult dataclass only; not added to scan_runs columns"
  - "Duplicate skips logged as scan.duplicate_skipped events plus embedded in scan.completed details"
  - "Stale link deletion deferred to Plan 03-03 per first-scan slice scope"

patterns-established:
  - "DocumentScanService mirrors StudentImportService session lifecycle and chunked upsert"
  - "MountValidator.validate_or_raise gates scan before filesystem walk"

requirements-completed: [LINK-01, LINK-02, LINK-05]

duration: 35min
completed: 2026-06-22
status: complete
---

# Phase 03 Plan 02: First Scan Path Summary

**DocumentScanService walks six fixture folders, upserts student_documents links, replaces scan_orphans per run — proven by green integration tests against Postgres**

## Performance

- **Duration:** 35 min
- **Started:** 2026-06-22T22:00:00Z
- **Completed:** 2026-06-22T22:35:00Z
- **Tasks:** 3
- **Files modified:** 7

## Accomplishments

- Integration tests (RED then GREEN) for matched-file linking and orphan persistence
- Migration 003 creates `scan_orphans` with FK to `scan_runs`; applied at head in Docker
- `DocumentScanService` validates mount, loads DB patterns, upserts links, replaces orphan snapshot, audits post-commit

## Task Commits

Each task was committed atomically:

1. **Task 1: Failing integration tests for first scan** - `5971553` (test)
2. **Task 2: scan_orphans schema and migration push** - `096961d` (feat)
3. **Task 3: DocumentScanService first-scan path** - `a857999` (feat)

**Plan metadata:** pending (this commit)

## Files Created/Modified

- `tests/integration/test_document_scan.py` - LINK-02/LINK-05 integration coverage with DATA_ROOT monkeypatch
- `alembic/versions/003_scan_orphans.py` - scan_orphans table migration
- `src/spcs/models/scan_orphans.py` - ScanOrphan ORM model
- `src/spcs/services/document_scan.py` - DocumentScanService + ScanResult dataclass
- `tests/integration/test_migrations.py` - EXPECTED_TABLES includes scan_orphans
- `src/spcs/models/__init__.py`, `alembic/env.py` - model registration

## Decisions Made

- ScanResult holds links_cleared/links_updated placeholders for Plan 03-03 CLI; no scan_runs column extension
- scan.started and scan.completed both emitted post-commit; duplicate alternates also get scan.duplicate_skipped events
- First-scan slice skips stale link deletion (D-04) — deferred to Plan 03-03

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- Docker image rebuild required after each task to pick up source changes (no bind-mount on app service)
- Verification run via `docker compose exec app` with `uv sync --group dev`

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- First scan path ready for idempotent re-scan, stale reconciliation, and CLI in Plan 03-03
- Integration test file can be extended with idempotent and stale-link scenarios

## Self-Check: PASSED

- FOUND: alembic/versions/003_scan_orphans.py
- FOUND: src/spcs/models/scan_orphans.py
- FOUND: src/spcs/services/document_scan.py
- FOUND: tests/integration/test_document_scan.py
- FOUND: 5971553
- FOUND: 096961d
- FOUND: a857999

---
*Phase: 03-file-discovery-linking*
*Completed: 2026-06-22*
