---
phase: 03-file-discovery-linking
plan: "01"
subsystem: testing
tags: [python, regex, pathlib, pytest, filename-matching]

requires:
  - phase: 02-student-import
    provides: normalize_student_number and student records for future linking
provides:
  - Shared filename_matcher module with DB-driven regex parsing
  - Fixture tree for six document folder types
  - Unit tests for LINK-01, LINK-03, D-01, D-10, D-11, D-12
affects: [03-file-discovery-linking]

tech-stack:
  added: []
  patterns:
    - "DB-driven regex with re.IGNORECASE for case-insensitive prefix matching"
    - "Exact canonical basename tie-break for duplicate files (D-01/D-03)"
    - "Lowercase extension normalization in stored relative paths (D-11)"

key-files:
  created:
    - src/spcs/services/filename_matcher.py
    - tests/fixtures/Student/
    - tests/unit/test_filename_matcher.py
    - tests/unit/test_document_scan_service.py
  modified: []

key-decisions:
  - "Canonical Picture extension is .jpg; .jpeg accepted on disk per D-10"
  - "pick_canonical_match uses exact basename match, no mtime logic per D-01"
  - "student_has_matching_file deferred integration; student_import refactor in Plan 03-03"

patterns-established:
  - "MatchResult dataclass carries student_number, document_type_code, paths"
  - "iter_scannable_files mirrors mount_validator scan depth and skips FileNotExist.txt"

requirements-completed: [LINK-01, LINK-03]

duration: 25min
completed: 2026-06-22
status: complete
---

# Phase 03 Plan 01: Filename Matcher Summary

**Shared filename_matcher with case-insensitive regex parsing, canonical duplicate tie-break, recursive Picture walk, and lowercase extension normalization — proven by 9 green unit tests**

## Performance

- **Duration:** 25 min
- **Started:** 2026-06-22T21:30:00Z
- **Completed:** 2026-06-22T21:55:00Z
- **Tasks:** 3
- **Files modified:** 11

## Accomplishments

- Created `tests/fixtures/Student/` tree covering all six document folder types with matched, duplicate, case-variant, orphan, and nested Picture files
- Implemented `filename_matcher.py` exporting compile_pattern, match_filename, canonical_basename, normalize_relative_path, iter_scannable_files, pick_canonical_match, student_has_matching_file
- All nine unit tests pass in Docker (Python 3.12): matcher conventions, case-insensitivity, canonical tie-break, path normalization, near-miss skip, recursive/flat walk depths

## Task Commits

Each task was committed atomically:

1. **Task 1: Fixture tree and failing matcher unit tests** - `1b52364` (test)
2. **Task 2: Implement shared filename_matcher module** - `94ffb46` (feat)
3. **Task 3: Walk-depth unit tests green** - `1c6cc7e` (test)

**Plan metadata:** pending (this commit)

## Files Created/Modified

- `src/spcs/services/filename_matcher.py` - DB-driven regex matcher, canonical tie-break, path normalization, folder walk helpers
- `tests/fixtures/Student/` - Minimal fixture tree for matched, duplicate, orphan, case, and nested picture files
- `tests/unit/test_filename_matcher.py` - Unit coverage for LINK-01, LINK-03, D-01, D-10, D-11, D-12
- `tests/unit/test_document_scan_service.py` - Walk depth tests for recursive Picture and flat PDF folders

## Decisions Made

- Followed RESEARCH canonical basename table; Picture canonical uses `.jpg`, accepts `.jpeg` on disk
- `student_has_matching_file` implemented as boolean wrapper but student_import refactor deferred to Plan 03-03 per plan
- Task 3 walk tests were fully authored in Task 1 (TDD RED); Task 3 commit marks verification green after matcher implementation

## Deviations from Plan

### Auto-fixed Issues

None - plan executed as written.

### Environment Notes

- Worktree isolation (`worktree-agent-*` at base `716fabe`) was not present; execution continued on `spcs-dev` where Task 1 was already committed
- Local Python 3.14 incompatible with project pin; verification run via Docker (`uv run pytest`)

## Issues Encountered

- `uv` not available on host PATH; used Docker build with `uv sync --group dev` for test execution
- Windows case-insensitive filesystem: `ac001234.pdf` fixture omitted (collapses with `AC001234.pdf`); case test uses string matching only

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Matcher and walk helpers ready for `DocumentScanService` in Plan 03-02
- `student_has_matching_file` available for student_import refactor in Plan 03-03
- Integration tests and orphan persistence remain in subsequent plans

## Self-Check: PASSED

- FOUND: src/spcs/services/filename_matcher.py
- FOUND: tests/fixtures/Student/
- FOUND: tests/unit/test_filename_matcher.py
- FOUND: tests/unit/test_document_scan_service.py
- FOUND: 1b52364
- FOUND: 94ffb46
- FOUND: 1c6cc7e

---
*Phase: 03-file-discovery-linking*
*Completed: 2026-06-22*
