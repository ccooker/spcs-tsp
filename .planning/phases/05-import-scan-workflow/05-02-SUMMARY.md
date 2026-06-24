---
phase: 05-import-scan-workflow
plan: 02
subsystem: api
tags: [python, typer, cli, integration-tests, import, scan, rich]

requires:
  - phase: 05-import-scan-workflow
    plan: 01
    provides: ImportScanWorkflow orchestrator and ImportScanResult
provides:
  - Top-level spcs import-and-scan Typer command (D-01, D-02)
  - CLI exit semantics and dual Rich table output (D-07–D-12)
  - Integration tests proving combo ≡ sequential import+scan
affects:
  - 05-import-scan-workflow (plan 03 README update)
  - API-03 REST import/scan trigger

tech-stack:
  added: []
  patterns:
    - "First top-level @app.command on root Typer app (not sub-app)"
    - "Combo handler reuses _render_summary and _render_scan_summary verbatim"
    - "Integration equivalence via DB reset between sequential and combo paths"

key-files:
  created:
    - tests/integration/test_import_scan_workflow.py
  modified:
    - src/spcs/cli.py

key-decisions:
  - "import-and-scan registered on root app per D-01, not under import_app"
  - "Equivalence test resets test students between paths for comparable DB state"
  - "Scan metric comparison includes links_cleared and links_updated (stale-link ROADMAP terms)"

patterns-established:
  - "Combo CLI: ImportScanWorkflow().run → _render_summary → scan gates → _render_scan_summary"
  - "Integration test _reset_test_students helper for isolated ENH-01 runs"

requirements-completed: [ENH-01]

duration: 20min
completed: 2026-06-23
status: complete
---

# Phase 5 Plan 02: Import-and-Scan CLI Summary

**Top-level `spcs import-and-scan` Typer command delegating to ImportScanWorkflow with dual Rich tables and integration tests proving observational equivalence to sequential commands**

## Performance

- **Duration:** 20 min
- **Started:** 2026-06-24T04:05:00Z
- **Completed:** 2026-06-24T04:25:00Z
- **Tasks:** 2
- **Files modified:** 2

## Accomplishments

- Registered `@app.command("import-and-scan")` on root Typer app with same CSV path validation as `import students`
- Handler shows import summary first, exits 1 on import failure without scan table, shows mount error after import on scan failure
- Two integration tests pass in Docker: end-to-end combo and sequential metric equivalence
- `import_students` and `scan_documents` handlers unchanged (D-03)

## Task Commits

Each task was committed atomically:

1. **Task 1: Register top-level import-and-scan Typer command** - `7fc07cd` (feat)
2. **Task 2: Integration tests for combo and sequential equivalence** - `772dfc2` (test)

## Files Created/Modified

- `src/spcs/cli.py` - Added ImportScanWorkflow import and import-and-scan command handler
- `tests/integration/test_import_scan_workflow.py` - ENH-01 end-to-end and equivalence integration tests

## Decisions Made

- Equivalence test runs sequential path first, resets test students (011018, 220019), then runs combo on fresh copy for comparable metrics
- Docker volume mounts used for verification (host lacks uv/Python 3.12)

## Deviations from Plan

### Auto-fixed Issues

**1. [Environment] Host Python verification unavailable**
- **Found during:** Task 1 verification
- **Issue:** Host Python 3.14 lacks project deps; `uv` not on PATH
- **Fix:** Ran verification and pytest via `docker compose run` with src/tests volume mounts
- **Verification:** Command registration check OK; 2/2 integration tests passed

---

**Total deviations:** 1 (environment workaround)
**Impact on plan:** No scope or behavior changes; deliverables match plan intent.

## Issues Encountered

- PowerShell requires `;` instead of `&&` for command chaining
- Resolved test execution via Docker per established project pattern from plan 05-01

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- CLI command operational for README update (plan 03, D-13–D-16)
- Integration suite ready for wave-level validation in 05-VALIDATION.md
- Service + CLI layers complete for future API-03 REST trigger

## Self-Check: PASSED

- FOUND: src/spcs/cli.py
- FOUND: tests/integration/test_import_scan_workflow.py
- FOUND: .planning/phases/05-import-scan-workflow/05-02-SUMMARY.md
- FOUND: commit 7fc07cd
- FOUND: commit 772dfc2

---
*Phase: 05-import-scan-workflow*
*Completed: 2026-06-23*
