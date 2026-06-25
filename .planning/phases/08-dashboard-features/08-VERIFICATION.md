---
phase: 08-dashboard-features
verified: 2026-06-24T21:45:00Z
status: gaps_found
score: 14/17 must-haves verified
behavior_unverified: 2
overrides_applied: 0
gaps:
  - truth: "Filter state syncs to URL search params q, class, year, status (D-09, D-17)"
    status: failed
    reason: "CR-01 debounce race — clearing filters resets localQ and URL immediately, but debouncedQ still holds the old value for up to 300ms; the sync effect writes stale q back into the URL (StudentFilterBar.tsx:36-45)"
    artifacts:
      - path: web/src/components/filters/StudentFilterBar.tsx
        issue: "useEffect pushes debouncedQ to URL without checking localQ !== debouncedQ guard"
    missing:
      - "Add localQ !== debouncedQ early return in debounce sync effect (per 08-REVIEW.md CR-01 fix)"
  - truth: "Back link returns to /students preserving filter query params"
    status: failed
    reason: "Success-path back link preserves location.search (StudentDetailPage.tsx:74-75), but NotFoundLayout links to /students without search params (line 31)"
    artifacts:
      - path: web/src/pages/StudentDetailPage.tsx
        issue: "NotFoundLayout Back to Students drops active filter context"
    missing:
      - "Pass location.search to NotFoundLayout and use Link to={{ pathname: '/students', search: backSearch }}"
behavior_unverified_items:
  - truth: "Matrix sticky identity columns and header remain visible while scrolling large cohorts (D-07)"
    test: "Load /matrix with 50+ students; scroll horizontally and vertically"
    expected: "Student Number, Name, Class, Year columns and header row stay pinned"
    why_human: "CSS sticky classes are present but visual pinning behavior requires browser layout"
  - truth: "Export CSV quick action reflects typed search text within debounce window (WR-01)"
    test: "Type a search term, click Export CSV within 300ms before URL updates"
    expected: "Download includes the visible search text, not the previous URL q param"
    why_human: "handleExportCsv reads searchParams not debouncedQ/localQ — edge-case behavior needs manual timing test"
human_verification:
  - test: "Clear filters after typing a search query on Matrix or Students page"
    expected: "All four filter fields reset and URL loses q/class/year/status params permanently (no query reappearing after ~300ms)"
    why_human: "CR-01 race condition is code-confirmed but requires timed browser interaction to reproduce"
  - test: "Navigate to invalid /students/BAD999 from a filtered Students list; click Back to Students"
    expected: "Returns to /students with original filter query params intact"
    why_human: "404 NotFoundLayout currently drops search params — verify after fix or confirm gap"
  - test: "Download CSV from Export page and filter-bar quick action with class filter active"
    expected: "Browser saves cohort-report-YYYY-MM-DD.csv with CLI columns matching filtered roster"
    why_human: "Server streaming and Content-Disposition require browser download verification"
---

# Phase 8: Dashboard Features Verification Report

**Phase Goal:** Administrators can analyze, filter, and export completeness data in the browser
**Verified:** 2026-06-24T21:45:00Z
**Status:** gaps_found
**Re-verification:** No — initial verification

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
| --- | ------- | ---------- | -------------- |
| 1 | Admin can view completeness matrix showing students × six document types with present/missing indicators (UI-02, SC-1) | ✓ VERIFIED | `CompletenessMatrix.tsx` renders 6 doc columns with green `Check` / red `X` icons; consumes `student.documents.*` booleans from API |
| 2 | Admin can search and filter by student number, name, class, and completeness status (UI-03, SC-2) | ✓ VERIFIED | `COHORT_SQL` filters q/class/year/status in SQL; `StudentFilterBar` exposes four fields; `useFilteredStudents` refetches on URL params |
| 3 | Admin can drill into per-student document detail from matrix or search results (SC-3) | ✓ VERIFIED | Row `Link` to `/students/:studentNumber` in matrix/students tables; `StudentDetailPage` + `StudentChecklist` six rows |
| 4 | Admin can export current completeness report as CSV (UI-04, SC-4) | ✓ VERIFIED | `export_students_csv` streams CLI columns; `ExportPanel` + filter-bar `downloadCohortCsv` pass active filter params |
| 5 | GET /api/v1/students accepts q, class, year, status and filters in SQL (D-11) | ✓ VERIFIED | `completeness.py:102-113` parameterized WHERE; `deps.py` `StudentFilterParams` shared by list and export |
| 6 | Roster items include six document presence booleans (UI-02) | ✓ VERIFIED | `CohortRow.doc_*` fields; `DocumentPresence` on `StudentListItem.from_cohort_row` |
| 7 | GET /api/v1/students/meta returns distinct class/year values | ✓ VERIFIED | `student_roster_meta` route calls `get_roster_meta()` |
| 8 | GET /api/v1/students/export.csv streams CSV lowest-score-first with CLI columns (D-17–D-19) | ✓ VERIFIED | `CSV_COLUMNS` tuple; `_cohort_csv_generator`; shared `get_cohort` sort in SQL ORDER BY |
| 9 | /meta and /export.csv routes register before /{student_number} | ✓ VERIFIED | Route order in `students.py`: list → meta → export.csv → detail |
| 10 | Matrix, Students, Export routes under DashboardLayout; home at / unchanged (D-01, D-02) | ✓ VERIFIED | `App.tsx` nested routes under `DashboardLayout`; `/` → `DashboardPage` |
| 11 | Sidebar shows Dashboard, Matrix, Students, Export nav items (D-03) | ✓ VERIFIED | `AppSidebar.tsx` four `NavLink` items with correct labels |
| 12 | Shared filter bar with four fields and Export CSV quick action (D-09, D-10, D-16) | ✓ VERIFIED | `StudentFilterBar.tsx` search + class/year/status selects + Export CSV button |
| 13 | Text search debounces ~300ms before updating URL (D-12) | ✓ VERIFIED | `useDebouncedValue(localQ, 300)` in filter bar |
| 14 | Filter state syncs to URL search params q, class, year, status (D-09, D-17) | ✗ FAILED | CR-01: clear-filters race rewrites stale `debouncedQ` back to URL — see gaps |
| 15 | Matrix sticky identity columns + header; full doc column names (D-06–D-08) | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED | Sticky CSS classes present (`STICKY_COL_*`, `DOC_COLUMNS` labels); visual pinning not exercised by test |
| 16 | Students page flat roster without doc-type columns (D-04) | ✓ VERIFIED | `StudentsTable.tsx` — identity + score/status/missing only |
| 17 | Row click navigates to /students/:studentNumber preserving filters (D-14) | ✓ VERIFIED | Matrix/students `Link` includes `search: location.search` |
| 18 | Student detail shows six-row checklist with type/status/path (D-13, D-15) | ✓ VERIFIED | `StudentChecklist.tsx` renders `document_type_name`, status, path \|\| "MISSING" |
| 19 | Back link returns to /students preserving filter query params | ✗ FAILED | Success back link preserves search; `NotFoundLayout` drops params — see gaps |
| 20 | Export page read-only filter summary + Download CSV (D-16) | ✓ VERIFIED | `ExportPanel.tsx` summary card + primary download button |
| 21 | NeedsAttentionTable rows navigate to student detail (D-14) | ✓ VERIFIED | `NeedsAttentionTable.tsx:80-81` `Link to={/students/${sn}}` |
| 22 | 404 student shows not-found layout with Back to Students CTA | ✓ VERIFIED | `NotFoundLayout` with message and button (CTA lacks filter preservation) |

**Score:** 14/17 truths verified (2 present, behavior-unverified; 2 failed)

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/spcs/services/completeness.py` | Extended get_cohort with q/status + doc pivot | ✓ VERIFIED | 258 lines; `doc_picture`…`doc_transcript` in SQL pivot |
| `src/spcs/schemas/api/students.py` | DocumentPresence, StudentRosterMeta | ✓ VERIFIED | Models + `from_cohort_row` mapping |
| `src/spcs/api/routes/students.py` | List, meta, export, detail routes | ✓ VERIFIED | All four endpoints wired |
| `tests/integration/test_api_students.py` | Integration tests for filters/export | ✓ VERIFIED | 554 lines, 13 test functions (not executed — pytest unavailable locally) |
| `web/src/lib/filters.ts` | URL ↔ StudentFilters helpers | ✓ VERIFIED | Round-trip tested in `filters.test.ts` |
| `web/src/components/filters/StudentFilterBar.tsx` | Shared filter bar | ✓ VERIFIED | 171 lines; CR-01 bug in debounce sync |
| `web/src/components/matrix/CompletenessMatrix.tsx` | Sticky matrix table | ✓ VERIFIED | 233 lines; Check/X cells |
| `web/src/pages/StudentDetailPage.tsx` | Drill-down page | ✓ VERIFIED | Checklist wired; 404 back link gap |
| `web/src/components/export/ExportPanel.tsx` | Filter summary + download | ✓ VERIFIED | 105 lines |

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `students.py` | `completeness.py` | `get_cohort` shared by list/export | ✓ WIRED | gsd-tools + manual confirm |
| `students.py` | `schemas/api/students.py` | `from_cohort_row` | ✓ WIRED | gsd-tools verified |
| `StudentFilterBar` | `filters.ts` | `useSearchParams` round-trip | ✓ WIRED | gsd-tools verified |
| `useFilteredStudents` | `api.ts` | `fetchAllFilteredStudents` | ✓ WIRED | gsd-tools verified |
| `StudentFilterBar` | `api.ts` | `downloadCohortCsv` on Export click | ✓ WIRED | Manual: imports and calls `downloadCohortCsv` |
| `MatrixPage` | `CompletenessMatrix` | passes filtered roster with documents | ✓ WIRED | `useFilteredStudents` → matrix props |
| `CompletenessMatrix` | `/students/:id` | row Link with search | ✓ WIRED | Template literal path + `location.search` |
| `StudentDetailPage` | API detail | `useStudentDetail` → `fetchStudentDetail` | ✓ WIRED | Hook chain confirmed |
| `ExportPanel` | `api.ts` | `downloadCohortCsv(filters)` | ✓ WIRED | gsd-tools verified |
| `NeedsAttentionTable` | `/students/:id` | row Link | ✓ WIRED | gsd-tools verified |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `CompletenessMatrix` | `students[].documents.*` | `useFilteredStudents` → `GET /api/v1/students?q=…` | Yes — SQL pivot booleans | ✓ FLOWING |
| `StudentsTable` | `students[]` | Same filtered roster query | Yes | ✓ FLOWING |
| `ExportPanel` | `filters` from URL | `filtersFromSearchParams(searchParams)` | Yes — mirrors active URL filters | ✓ FLOWING |
| `StudentChecklist` | `checklist[]` | `useStudentDetail` → `GET /api/v1/students/{sn}` | Yes — six API rows | ✓ FLOWING |
| `StudentFilterBar` | class/year dropdowns | `useRosterMeta` → `GET /api/v1/students/meta` | Yes | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Filter URL round-trip helpers | `npm test -- --run` in `web/` | 16/16 passed (includes `filters.test.ts`) | ✓ PASS |
| Integration tests for q/status/export | `pytest tests/integration/test_api_students.py` | pytest not available in verifier environment | ? SKIP |
| Named test exists for q filter | grep `test_roster_q_filter` | Found in test file | ✓ PASS (exists) |
| Named test exists for export CSV | grep `test_export_csv_columns` | Found in test file | ✓ PASS (exists) |

### Probe Execution

Step 7c: SKIPPED — no probe scripts declared or conventional `scripts/*/tests/probe-*.sh` for this UI phase.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| UI-02 | 08-01, 08-03, 08-04 | Completeness matrix view (students × document types) | ✓ SATISFIED | Matrix page + API doc booleans + Check/X UI |
| UI-03 | 08-01, 08-02, 08-03, 08-04 | Student search and filter by number, name, class, status | ⚠️ PARTIAL | Server-side filters work; clear-filters race (CR-01) breaks reset UX |
| UI-04 | 08-01, 08-02, 08-04 | Export completeness report as CSV | ✓ SATISFIED | Server streaming endpoint + Export page + quick action |

No orphaned requirements — all three Phase 8 IDs appear in plan frontmatter.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| `StudentFilterBar.tsx` | 36-45 | Debounce sync without localQ guard | 🛑 Blocker | CR-01 — clear filters undone after 300ms |
| `StudentDetailPage.tsx` | 31 | Back link without search params | ⚠️ Warning | WR-02 — 404 loses filter context |
| `StudentFilterBar.tsx` | 64 | Export reads URL not debounced input | ⚠️ Warning | WR-01 — stale export within debounce window |
| `completeness.py` | 106-107 | ILIKE without `%`/`_` escape | ⚠️ Warning | WR-03 — wildcard search semantics |
| `students.py` | 37 | CSV sanitize omits leading tab | ℹ️ Info | WR-04 — minor injection hardening gap |

No TBD/FIXME/XXX debt markers in phase-modified files.

### Human Verification Required

### 1. Clear filters after search (CR-01)

**Test:** Type a search query on Matrix, click "Clear filters"
**Expected:** URL and input stay empty; filtered roster reloads unfiltered
**Why human:** Code confirms race — stale `debouncedQ` can rewrite `q` param after clear

### 2. Sticky matrix columns

**Test:** Load matrix with many students; scroll horizontally and vertically
**Expected:** Identity columns and header row remain visible
**Why human:** CSS sticky present but layout behavior requires browser

### 3. CSV download end-to-end

**Test:** Apply class filter, download CSV from Export page and filter-bar button
**Expected:** File downloads with filtered rows and CLI column headers
**Why human:** Browser blob download and Content-Disposition not testable via grep

### Gaps Summary

Phase 8 delivers the full dashboard feature surface — backend filters/export, matrix and students views, drill-down detail, and CSV export are implemented and wired. Two gaps block a clean pass:

1. **CR-01 debounce clear bug** (`StudentFilterBar.tsx:36-45`): The debounce sync effect writes `debouncedQ` to the URL without checking whether `localQ` has already been cleared. This breaks the UI-SPEC "Clear filters resets all four fields" contract and fails the filter URL-sync must-have.

2. **404 back link drops filters** (`StudentDetailPage.tsx:31`): The success-path back navigation preserves `location.search`, but `NotFoundLayout` links to bare `/students`, failing the must-have and UI-SPEC back-navigation requirement.

Secondary warnings from code review (WR-01 export stale search, WR-03 ILIKE wildcards) do not block core goal achievement but should be addressed in a gap-closure plan.

---

_Verified: 2026-06-24T21:45:00Z_
_Verifier: Claude (gsd-verifier)_
