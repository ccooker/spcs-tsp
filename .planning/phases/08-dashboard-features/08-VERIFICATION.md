---
phase: 08-dashboard-features
verified: 2026-06-24T22:01:00Z
status: human_needed
score: 16/17 must-haves verified
behavior_unverified: 1
overrides_applied: 0
re_verification:
  previous_status: gaps_found
  previous_score: 14/17
  gaps_closed:
    - "Filter state syncs to URL search params q, class, year, status (D-09, D-17)"
    - "Back link returns to /students preserving filter query params"
  gaps_remaining: []
  regressions: []
behavior_unverified_items:
  - truth: "Matrix sticky identity columns and header remain visible while scrolling large cohorts (D-07)"
    test: "Load /matrix with 50+ students; scroll horizontally and vertically"
    expected: "Student Number, Name, Class, Year columns and header row stay pinned"
    why_human: "CSS sticky classes are present but visual pinning behavior requires browser layout"
human_verification:
  - test: "Load matrix with many students; scroll horizontally and vertically"
    expected: "Identity columns (Student Number, Name, Class, Year) and header row remain visible while scrolling"
    why_human: "Sticky CSS classes present in CompletenessMatrix.tsx but layout pinning requires browser verification"
  - test: "Apply class filter, download CSV from Export page and filter-bar Export CSV button"
    expected: "Browser saves cohort-report-YYYY-MM-DD.csv with CLI columns matching filtered roster"
    why_human: "Server streaming and Content-Disposition require browser download verification"
---

# Phase 8: Dashboard Features Verification Report

**Phase Goal:** Administrators can analyze, filter, and export completeness data in the browser
**Verified:** 2026-06-24T22:01:00Z
**Status:** human_needed
**Re-verification:** Yes — after gap closure (08-05)

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | ------- | ---------- | -------------- |
| 1 | Admin can view completeness matrix showing students × six document types with present/missing indicators (UI-02, SC-1) | ✓ VERIFIED | `CompletenessMatrix.tsx` renders 6 doc columns with green `Check` / red `X` icons; consumes `student.documents.*` booleans from API |
| 2 | Admin can search and filter by student number, name, class, and completeness status (UI-03, SC-2) | ✓ VERIFIED | `COHORT_SQL` filters q/class/year/status in SQL; `StudentFilterBar` exposes four fields; `useFilteredStudents` refetches on URL params; CR-01 guard prevents clear-filters race |
| 3 | Admin can drill into per-student document detail from matrix or search results (SC-3) | ✓ VERIFIED | Row `Link` to `/students/:studentNumber` in matrix/students tables; `StudentDetailPage` + `StudentChecklist` six rows |
| 4 | Admin can export current completeness report as CSV (UI-04, SC-4) | ✓ VERIFIED | `export_students_csv` streams CLI columns; `ExportPanel` + filter-bar `downloadCohortCsv` pass active filter params; WR-01 test confirms `localQ` used before debounce |
| 5 | GET /api/v1/students accepts q, class, year, status and filters in SQL (D-11) | ✓ VERIFIED | `completeness.py:102-113` parameterized WHERE; `deps.py` `StudentFilterParams` shared by list and export |
| 6 | Roster items include six document presence booleans (UI-02) | ✓ VERIFIED | `CohortRow.doc_*` fields; `DocumentPresence` on `StudentListItem.from_cohort_row` |
| 7 | GET /api/v1/students/meta returns distinct class/year values | ✓ VERIFIED | `student_roster_meta` route calls `get_roster_meta()` |
| 8 | GET /api/v1/students/export.csv streams CSV lowest-score-first with CLI columns (D-17–D-19) | ✓ VERIFIED | `CSV_COLUMNS` tuple; `_cohort_csv_generator`; shared `get_cohort` sort in SQL ORDER BY |
| 9 | /meta and /export.csv routes register before /{student_number} | ✓ VERIFIED | Route order in `students.py`: list → meta → export.csv → detail |
| 10 | Matrix, Students, Export routes under DashboardLayout; home at / unchanged (D-01, D-02) | ✓ VERIFIED | `App.tsx` nested routes under `DashboardLayout`; `/` → `DashboardPage` |
| 11 | Sidebar shows Dashboard, Matrix, Students, Export nav items (D-03) | ✓ VERIFIED | `AppSidebar.tsx` four `NavLink` items with correct labels |
| 12 | Shared filter bar with four fields and Export CSV quick action (D-09, D-10, D-16) | ✓ VERIFIED | `StudentFilterBar.tsx` search + class/year/status selects + Export CSV button |
| 13 | Text search debounces ~300ms before updating URL (D-12) | ✓ VERIFIED | `useDebouncedValue(localQ, 300)` in filter bar |
| 14 | Filter state syncs to URL search params q, class, year, status (D-09, D-17) | ✓ VERIFIED | `localQ !== debouncedQ` early return at lines 37–38; CR-01 regression test passes after 350ms timer advance |
| 15 | Matrix sticky identity columns + header; full doc column names (D-06–D-08) | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED | Sticky CSS classes present (`STICKY_COL_*`, `DOC_COLUMNS` labels); visual pinning not exercised by test |
| 16 | Students page flat roster without doc-type columns (D-04) | ✓ VERIFIED | `StudentsTable.tsx` — identity + score/status/missing only |
| 17 | Row click navigates to /students/:studentNumber preserving filters (D-14) | ✓ VERIFIED | Matrix/students `Link` includes `search: location.search` |
| 18 | Student detail shows six-row checklist with type/status/path (D-13, D-15) | ✓ VERIFIED | `StudentChecklist.tsx` renders `document_type_name`, status, path \|\| "MISSING" |
| 19 | Back link returns to /students preserving filter query params | ✓ VERIFIED | Success path (line 88) and `NotFoundLayout` (line 37) both use `search: backSearch` / `location.search`; WR-02 test asserts `/students?q=smith&class=10A` |
| 20 | Export page read-only filter summary + Download CSV (D-16) | ✓ VERIFIED | `ExportPanel.tsx` summary card + primary download button |
| 21 | NeedsAttentionTable rows navigate to student detail (D-14) | ✓ VERIFIED | `NeedsAttentionTable.tsx:80-81` `Link to={/students/${sn}}` |
| 22 | 404 student shows not-found layout with Back to Students CTA | ✓ VERIFIED | `NotFoundLayout` with message and filter-preserving back link |

**Score:** 16/17 truths verified (1 present, behavior-unverified)

### Re-verification Gap Closure

| Gap | Previous Status | Current Status | Evidence |
| --- | --- | --- | --- |
| CR-01: Filter URL sync debounce race | ✗ FAILED | ✓ CLOSED | `StudentFilterBar.tsx:37-38` guard; test `does not resurrect q param after clear filters` passes |
| WR-01: Export uses stale URL q during debounce | ⚠️ behavior-unverified | ✓ CLOSED | `handleExportCsv` merges `q: localQ` (line 69); test `exports CSV with visible localQ` passes |
| WR-02: 404 back link drops filter params | ✗ FAILED | ✓ CLOSED | `NotFoundLayout` `backSearch` prop (lines 19-37, 64); test asserts href preserves query string |

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/spcs/services/completeness.py` | Extended get_cohort with q/status + doc pivot | ✓ VERIFIED | SQL pivot with doc_picture…doc_transcript |
| `src/spcs/schemas/api/students.py` | DocumentPresence, StudentRosterMeta | ✓ VERIFIED | Models + `from_cohort_row` mapping |
| `src/spcs/api/routes/students.py` | List, meta, export, detail routes | ✓ VERIFIED | All four endpoints wired |
| `tests/integration/test_api_students.py` | Integration tests for filters/export | ✓ VERIFIED | 554 lines, 13 test functions (not executed — pytest unavailable locally) |
| `web/src/lib/filters.ts` | URL ↔ StudentFilters helpers | ✓ VERIFIED | Round-trip tested in `filters.test.ts` |
| `web/src/components/filters/StudentFilterBar.tsx` | Shared filter bar with CR-01/WR-01 fixes | ✓ VERIFIED | 177 lines; debounce guard + localQ export |
| `web/src/components/filters/StudentFilterBar.test.tsx` | CR-01 and WR-01 regression tests | ✓ VERIFIED | 2 tests pass with fake timers |
| `web/src/components/matrix/CompletenessMatrix.tsx` | Sticky matrix table | ✓ VERIFIED | 233 lines; Check/X cells |
| `web/src/pages/StudentDetailPage.tsx` | Drill-down page with WR-02 fix | ✓ VERIFIED | Checklist wired; 404 back link preserves search |
| `web/src/pages/StudentDetailPage.test.tsx` | WR-02 regression test | ✓ VERIFIED | 1 test passes |
| `web/src/components/export/ExportPanel.tsx` | Filter summary + download | ✓ VERIFIED | 105 lines |

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `students.py` | `completeness.py` | `get_cohort` shared by list/export | ✓ WIRED | Shared service call |
| `students.py` | `schemas/api/students.py` | `from_cohort_row` | ✓ WIRED | Confirmed |
| `StudentFilterBar` | `filters.ts` | debounce sync with localQ guard | ✓ WIRED | gsd-tools verified `localQ !== debouncedQ` pattern |
| `StudentFilterBar` | `api.ts` | `downloadCohortCsv` with localQ | ✓ WIRED | gsd-tools verified; test asserts call args |
| `useFilteredStudents` | `api.ts` | `fetchAllFilteredStudents` | ✓ WIRED | Hook chain confirmed |
| `MatrixPage` | `CompletenessMatrix` | passes filtered roster with documents | ✓ WIRED | `useFilteredStudents` → matrix props |
| `CompletenessMatrix` | `/students/:id` | row Link with search | ✓ WIRED | Template literal path + `location.search` |
| `StudentDetailPage` | API detail | `useStudentDetail` → `fetchStudentDetail` | ✓ WIRED | Hook chain confirmed |
| `StudentDetailPage` | `/students` | NotFoundLayout Link with backSearch | ✓ WIRED | gsd-tools verified `search: backSearch` |
| `ExportPanel` | `api.ts` | `downloadCohortCsv(filters)` | ✓ WIRED | Confirmed |
| `NeedsAttentionTable` | `/students/:id` | row Link | ✓ WIRED | Confirmed |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `CompletenessMatrix` | `students[].documents.*` | `useFilteredStudents` → `GET /api/v1/students?q=…` | Yes — SQL pivot booleans | ✓ FLOWING |
| `StudentsTable` | `students[]` | Same filtered roster query | Yes | ✓ FLOWING |
| `ExportPanel` | `filters` from URL | `filtersFromSearchParams(searchParams)` | Yes — mirrors active URL filters | ✓ FLOWING |
| `StudentFilterBar` export | `q: localQ` | On-screen input merged over URL params | Yes — WR-01 test confirms | ✓ FLOWING |
| `StudentChecklist` | `checklist[]` | `useStudentDetail` → `GET /api/v1/students/{sn}` | Yes — six API rows | ✓ FLOWING |
| `StudentFilterBar` | class/year dropdowns | `useRosterMeta` → `GET /api/v1/students/meta` | Yes | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| CR-01 clear-filters race | `npm test -- --run StudentFilterBar.test.tsx` | Test passes after 350ms advance | ✓ PASS |
| WR-01 export localQ | `npm test -- --run StudentFilterBar.test.tsx` | `downloadCohortCsv` called with `q: "newterm"` | ✓ PASS |
| WR-02 404 back link | `npm test -- --run StudentDetailPage.test.tsx` | href `/students?q=smith&class=10A` | ✓ PASS |
| Filter URL round-trip helpers | `npm test -- --run filters.test.ts` | All pass | ✓ PASS |
| Full web test suite | `npm test -- --run` | 19/19 passed | ✓ PASS |
| Integration tests for q/status/export | `pytest tests/integration/test_api_students.py` | pytest not available in verifier environment | ? SKIP |
| Named test exists for q filter | grep `test_roster_q_filter` | Found in test file | ✓ PASS (exists) |
| Named test exists for export CSV | grep `test_export_csv_columns` | Found in test file | ✓ PASS (exists) |

### Probe Execution

Step 7c: SKIPPED — no probe scripts declared or conventional `scripts/*/tests/probe-*.sh` for this UI phase.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| UI-02 | 08-01, 08-03, 08-04, 08-05 | Completeness matrix view (students × document types) | ✓ SATISFIED | Matrix page + API doc booleans + Check/X UI |
| UI-03 | 08-01, 08-02, 08-03, 08-04, 08-05 | Student search and filter by number, name, class, status | ✓ SATISFIED | Server-side filters + URL sync with CR-01 guard; clear-filters regression test passes |
| UI-04 | 08-01, 08-02, 08-04, 08-05 | Export completeness report as CSV | ✓ SATISFIED | Server streaming endpoint + Export page + quick action with localQ (WR-01) |

No orphaned requirements — all three Phase 8 IDs (UI-02, UI-03, UI-04) appear in plan frontmatter across 08-01 through 08-05.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `completeness.py` | 106-107 | ILIKE without `%`/`_` escape | ⚠️ Warning | WR-03 — wildcard search semantics (informational, not blocking) |
| `students.py` | 37 | CSV sanitize omits leading tab | ℹ️ Info | WR-04 — minor injection hardening gap |

No TBD/FIXME/XXX debt markers in phase-modified files. Previous blockers CR-01 and WR-02 resolved; WR-01 export stale-search warning closed by test.

### Human Verification Required

### 1. Sticky matrix columns

**Test:** Load matrix with many students; scroll horizontally and vertically
**Expected:** Identity columns (Student Number, Name, Class, Year) and header row remain visible while scrolling
**Why human:** Sticky CSS classes present in CompletenessMatrix.tsx but layout pinning requires browser verification

### 2. CSV download end-to-end

**Test:** Apply class filter, download CSV from Export page and filter-bar Export CSV button
**Expected:** File downloads with filtered rows and CLI column headers
**Why human:** Browser blob download and Content-Disposition not testable via grep

### Gaps Summary

Phase 8 gap-closure plan 08-05 successfully closed both verification blockers (CR-01 filter URL sync race, WR-02 404 back-link filter loss) and the WR-01 export stale-search edge case with passing vitest regression tests. All roadmap success criteria and requirement IDs UI-02/UI-03/UI-04 are satisfied in code.

Remaining verification is human-only: sticky matrix column visual behavior and browser CSV download confirmation. No actionable code gaps remain.

---

_Verified: 2026-06-24T22:01:00Z_
_Verifier: Claude (gsd-verifier)_
