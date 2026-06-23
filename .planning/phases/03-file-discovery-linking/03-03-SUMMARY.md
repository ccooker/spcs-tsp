---
phase: 03-file-discovery-linking
plan: "03"
subsystem: api
tags: [python, typer, sqlalchemy, pytest, document-scan, cli]

requires:
  - phase: 03-file-discovery-linking
    provides: DocumentScanService first-scan path and scan_orphans from Plan 03-02
provides:
  - Idempotent re-scan with stale link reconciliation (LINK-04, D-04, D-05)
  - spcs scan documents CLI with Rich aggregate summary (D-06, D-09)
  - student_import wired to shared filename_matcher (D-02)
affects: [04-completeness]

tech-stack:
  added: []
  patterns:
    - "Stale reconciliation deletes student_documents when resolve_document_path missing"
    - "ScanResult links_cleared/links_updated surfaced in CLI and audit JSON"
    - "Import file sanity check loads DocumentType rows from DB for shared matcher"

key-files:
  created: []
  modified:
    - src/spcs/services/document_scan.py
    - src/spcs/cli.py
    - src/spcs/services/student_import.py
    - tests/integration/test_document_scan.py

key-decisions:
  - "files_linked on scan_run reflects total active link rows after reconciliation"
  - "Stale delete uses resolve_document_path existence check only (D-04)"
  - "CLI shows six aggregate metrics; no orphan path listing per D-09"

patterns-established:
  - "scan documents command mirrors import students Rich table pattern"
  - "count_students_without_files queries DocumentType once per import run"

requirements-completed: [LINK-04]

duration: 45min
completed: 2026-06-22
status: complete
---

# Phase 03 Plan 03: Idempotent Re-Scan and CLI Summary

**Stale link reconciliation with resolve_document_path, spcs scan documents Rich summary, and shared matcher in import sanity check — 56 tests green in Docker**

## Performance

- **Duration:** 45 min
- **Started:** 2026-06-22T23:00:00Z
- **Completed:** 2026-06-22T23:45:00Z
- **Tasks:** 3
- **Files modified:** 4

## Accomplishments

- Integration tests for idempotent re-scan, stale link deletion, and moved-path updates (RED then GREEN)
- DocumentScanService reconciles missing files, tracks links_cleared/links_updated, idempotent upsert
- `spcs scan documents` CLI with aggregate Rich table; import uses shared `student_has_matching_file`

## Task Commits

Each task was committed atomically:

1. **Task 1: Failing idempotent and stale-link integration tests** - `905eb8d` (test)
2. **Task 2: Stale link reconciliation and idempotent re-scan** - `11384c9` (feat)
3. **Task 3: CLI scan command, import matcher refactor, full suite** - `bf0cb7e` (feat)

**Plan metadata:** `9d08729` (docs: complete plan)

## Files Created/Modified

- `tests/integration/test_document_scan.py` - LINK-04/D-04/D-05 integration coverage with tmp_path fixture copies
- `src/spcs/services/document_scan.py` - Stale reconciliation, links_cleared/links_updated metrics
- `src/spcs/cli.py` - `spcs scan documents` command with `_render_scan_summary`
- `src/spcs/services/student_import.py` - Removed duplicate matcher; uses filename_matcher with DB document types

## Decisions Made

- `files_linked` on ScanRun counts total active student_documents rows after reconciliation
- Stale deletion keyed on stored path missing via `resolve_document_path` under DATA_ROOT
- Mount validation failures raise typer.Exit(1) with error message; no per-orphan CLI paths

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- Docker image rebuild required after each task to pick up source changes (no bind-mount on app service)
- Full suite verification run via `docker compose exec app uv run pytest tests/ -x` (108s)

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 3 operator workflow complete: admin can scan and re-scan from CLI inside Docker
- Phase 4 completeness can derive present/missing from student_documents row presence
- All LINK-01–LINK-05 covered across plans 03-01–03-03

## Self-Check: PASSED

- FOUND: tests/integration/test_document_scan.py
- FOUND: src/spcs/services/document_scan.py
- FOUND: src/spcs/cli.py
- FOUND: src/spcs/services/student_import.py
- FOUND: 905eb8d
- FOUND: 11384c9
- FOUND: bf0cb7e

---
*Phase: 03-file-discovery-linking*
*Completed: 2026-06-22*
