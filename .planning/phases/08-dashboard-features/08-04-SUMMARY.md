---
phase: 08-dashboard-features
plan: 04
subsystem: ui
tags: [react, react-router, react-query, shadcn, export, drill-down, checklist]

requires:
  - phase: 08-dashboard-features
    plan: 01
    provides: Student detail API and CSV export endpoint
  - phase: 08-dashboard-features
    plan: 02
    provides: fetchStudentDetail, downloadCohortCsv, filter URL sync
  - phase: 08-dashboard-features
    plan: 03
    provides: Row-click Link pattern on matrix and students tables

provides:
  - StudentDetailPage with six-row checklist at /students/:studentNumber
  - ExportPanel with read-only filter summary and Download CSV action
  - NeedsAttentionTable row click drill-down on dashboard home

affects:
  - Phase 8 verification and ROADMAP success criteria 3 and 4

tech-stack:
  added: []
  patterns:
    - "StudentNotFoundError typed 404 for detail page not-found layout"
    - "ExportPanel reads filters from URL search params only (read-only recap)"
    - "Link className contents for NeedsAttentionTable row navigation"

key-files:
  created:
    - web/src/hooks/useStudentDetail.ts
    - web/src/components/students/StudentChecklist.tsx
    - web/src/pages/StudentDetailPage.tsx
    - web/src/components/export/ExportPanel.tsx
  modified:
    - web/src/lib/api.ts
    - web/src/App.tsx
    - web/src/pages/ExportPage.tsx
    - web/src/components/dashboard/NeedsAttentionTable.tsx

key-decisions:
  - "Used StudentNotFoundError class for 404 detection instead of status code checks in page component"
  - "Export page shows filter summary from URL params with no editable filter bar per UI-SPEC discretion"

patterns-established:
  - "Detail page back link preserves location.search filter query params"
  - "Checklist path column uses API path field with MISSING fallback"

requirements-completed: [UI-02, UI-03, UI-04]

duration: 18min
completed: 2026-06-24
status: complete
---

# Phase 8 Plan 04: Drill-Down, Export, and Dashboard Navigation Summary

**Dedicated student detail checklist page, filter-aware CSV export panel, and dashboard Needs Attention row navigation completing D-13 through D-18**

## Performance

- **Duration:** 18 min
- **Started:** 2026-06-24T21:18:00Z
- **Completed:** 2026-06-24T21:36:00Z
- **Tasks:** 3
- **Files modified:** 8

## Accomplishments

- Built `StudentDetailPage` with back link, header block, loading skeleton, and 404 not-found layout
- Created `StudentChecklist` six-row table with Present/Missing colors and monospace paths
- Built `ExportPanel` with read-only filter summary and Download CSV with preparing/error states
- Extended `NeedsAttentionTable` with row click navigation and View all students footer link

## Task Commits

Each task was committed atomically:

1. **Task 1: Student detail page, checklist component, and hook** - `0a2d38e` (feat)
2. **Task 2: ExportPanel and ExportPage** - `58dbeb9` (feat)
3. **Task 3: NeedsAttentionTable row click and optional footer link** - `99795cc` (feat)

## Files Created/Modified

- `web/src/hooks/useStudentDetail.ts` - React Query wrapper for GET /students/{sn} with retry false
- `web/src/components/students/StudentChecklist.tsx` - Six-row document checklist table (D-15)
- `web/src/pages/StudentDetailPage.tsx` - Drill-down route with back link and 404 handling (D-13)
- `web/src/components/export/ExportPanel.tsx` - Filter summary card and Download CSV button (D-16)
- `web/src/pages/ExportPage.tsx` - Export route wired to ExportPanel (UI-04)
- `web/src/lib/api.ts` - StudentNotFoundError for 404-aware fetchStudentDetail
- `web/src/App.tsx` - Replaced placeholder with StudentDetailPage import
- `web/src/components/dashboard/NeedsAttentionTable.tsx` - Row click navigation and footer link (D-14)

## Decisions Made

- Used `StudentNotFoundError` class so the detail page can distinguish 404 from other fetch failures
- Export page reads filters exclusively from URL search params — no editable filter bar on Export route

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] Fixed StudentNotFoundError TypeScript compile error**
- **Found during:** Task 1 (Student detail page)
- **Issue:** Parameter property syntax in error class failed tsc with `erasableSyntaxOnly` enabled
- **Fix:** Rewrote constructor with explicit `readonly studentNumber` field assignment
- **Files modified:** web/src/lib/api.ts
- **Committed in:** `0a2d38e` (Task 1 commit)

---

**Total deviations:** 1 auto-fixed (1 blocking)
**Impact on plan:** Required for build to pass; no scope change.

## Issues Encountered

- Worktree isolation unavailable on Windows (executed on `spcs-dev`; base commit matched orchestrator expectation 4157c62)

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Drill-down navigation complete across matrix, students list, and dashboard preview (D-14)
- Export page delivers server-generated CSV with filter summary (UI-04, D-16–D-18)
- Phase 8 ROADMAP success criteria 3 and 4 satisfied; ready for phase verification

## Self-Check: PASSED

- FOUND: web/src/hooks/useStudentDetail.ts
- FOUND: web/src/components/students/StudentChecklist.tsx
- FOUND: web/src/pages/StudentDetailPage.tsx
- FOUND: web/src/components/export/ExportPanel.tsx
- FOUND: web/src/pages/ExportPage.tsx
- FOUND: .planning/phases/08-dashboard-features/08-04-SUMMARY.md
- FOUND: 0a2d38e
- FOUND: 58dbeb9
- FOUND: 99795cc

---
*Phase: 08-dashboard-features*
*Completed: 2026-06-24*
