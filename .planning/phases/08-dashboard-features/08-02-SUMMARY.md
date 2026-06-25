---
phase: 08-dashboard-features
plan: 02
subsystem: ui
tags: [react, react-query, react-router, shadcn, vitest, filters, csv-export]

requires:
  - phase: 08-dashboard-features
    plan: 01
    provides: Filtered roster API, meta endpoint, export.csv, DocumentPresence DTOs
  - phase: 07-admin-dashboard-shell
    provides: DashboardLayout, AppSidebar shell, React Query patterns

provides:
  - URL-synced StudentFilters utilities (q, class, year, status)
  - Extended api.ts with filtered fetch, roster meta, CSV download
  - useDebouncedValue, useFilteredStudents, useRosterMeta hooks
  - Shared StudentFilterBar with Export CSV quick action
  - Routes and sidebar nav for Matrix, Students, Export pages

affects:
  - 08-03 matrix table implementation
  - 08-04 students list, export panel, student detail page

tech-stack:
  added:
    - shadcn select component
  patterns:
    - "URL search params as filter source of truth via filtersFromSearchParams"
    - "300ms debounced search before URL write and refetch"
    - "Filter-aware React Query key [students, filtered, filters]"

key-files:
  created:
    - web/src/lib/filters.ts
    - web/src/lib/filters.test.ts
    - web/src/lib/api.test.ts
    - web/src/hooks/useDebouncedValue.ts
    - web/src/hooks/useFilteredStudents.ts
    - web/src/hooks/useRosterMeta.ts
    - web/src/components/ui/select.tsx
    - web/src/components/filters/StudentFilterBar.tsx
    - web/src/pages/MatrixPage.tsx
    - web/src/pages/StudentsPage.tsx
    - web/src/pages/ExportPage.tsx
  modified:
    - web/src/lib/api.ts
    - web/src/lib/cohort-stats.test.ts
    - web/src/App.tsx
    - web/src/components/layout/AppSidebar.tsx

key-decisions:
  - "Kept useStudents unchanged for Dashboard home unfiltered aggregate (D-04)"
  - "Select sentinel __all__ values for empty class/year/status in dropdowns"
  - "Students nav highlights on both /students and /students/:studentNumber routes"

patterns-established:
  - "buildFilterQueryString maps class_name to class API param"
  - "downloadCohortCsv parses Content-Disposition with ISO-date fallback filename"
  - "NavLink + SidebarMenuButton asChild for four-item sidebar navigation"

requirements-completed: [UI-03, UI-04]

duration: 22min
completed: 2026-06-24
status: complete
---

# Phase 8 Plan 02: Frontend Filter Infrastructure Summary

**URL-synced filter bar with debounced search, filtered roster API client, four-item sidebar nav, and page route shells for Matrix, Students, and Export**

## Performance

- **Duration:** 22 min
- **Started:** 2026-06-24T21:25:00Z
- **Completed:** 2026-06-24T21:47:00Z
- **Tasks:** 3 (+ TDD test commit for Task 1)
- **Files modified:** 15

## Accomplishments

- Created `filters.ts` with URL round-trip helpers and `buildFilterQueryString` mapping `class_name` → `class`
- Extended `api.ts` with filtered pagination, roster meta, student detail, and blob CSV download
- Added React Query hooks for debounced filter fetch and 5-minute cached dropdown meta
- Built shared `StudentFilterBar` with four filter fields and Export CSV quick action
- Registered `/matrix`, `/students`, `/export`, `/students/:studentNumber` routes; extended sidebar to four NavLink items

## Task Commits

Each task was committed atomically:

1. **Task 1 (RED): Filter URL helpers and API unit tests** - `d6020bb` (test)
2. **Task 1 (GREEN): Filter utilities and API client extensions** - `c7ff48b` (feat)
3. **Task 2: Debounce hook, filtered-students hook, roster meta hook, shadcn select** - `4f6d7f3` (feat)
4. **Task 3: StudentFilterBar, routes, sidebar nav, page stubs** - `d2f61d9` (feat)

## Files Created/Modified

- `web/src/lib/filters.ts` - StudentFilters type and URL ↔ filter round-trip helpers
- `web/src/lib/filters.test.ts` - Round-trip and class param mapping tests
- `web/src/lib/api.test.ts` - Filtered fetch and export.csv URL assertion tests
- `web/src/lib/api.ts` - DocumentPresence, filtered fetch, meta, detail, CSV download
- `web/src/hooks/useDebouncedValue.ts` - Generic 300ms debounce hook
- `web/src/hooks/useFilteredStudents.ts` - Filter-aware React Query roster hook
- `web/src/hooks/useRosterMeta.ts` - Cached dropdown option source
- `web/src/components/ui/select.tsx` - shadcn Select primitive for filter dropdowns
- `web/src/components/filters/StudentFilterBar.tsx` - Shared filter bar with Export CSV
- `web/src/pages/MatrixPage.tsx` - Matrix route shell with filter bar
- `web/src/pages/StudentsPage.tsx` - Students route shell with filter bar
- `web/src/pages/ExportPage.tsx` - Export route shell (panel in 08-04)
- `web/src/App.tsx` - New routes under DashboardLayout
- `web/src/components/layout/AppSidebar.tsx` - Four NavLink sidebar items

## Decisions Made

- Kept `useStudents.ts` unchanged so Dashboard home continues unfiltered fetch (D-04)
- Used `__all__` sentinel values in Select components because Radix Select requires non-empty value strings
- Highlight Students nav when on detail route via separate `useMatch("/students/:studentNumber")`

## Deviations from Plan

None - plan executed exactly as written.

## Known Stubs

| File | Location | Reason | Resolved in |
|------|----------|--------|-------------|
| MatrixPage | placeholder div | Matrix table deferred to 08-03 | 08-03 |
| StudentsPage | placeholder div | Students table deferred to 08-03 | 08-03 |
| ExportPage | placeholder div | ExportPanel deferred to 08-04 | 08-04 |
| App.tsx | StudentDetailPlaceholder | Detail page deferred to 08-04 | 08-04 |

## Issues Encountered

- Worktree isolation unavailable on Windows (executed on `spcs-dev`; base commit matched orchestrator expectation 15df7f1)
- PowerShell lacks bash syntax for worktree HEAD check; verified branch/base via PowerShell equivalent

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Filter infrastructure ready for 08-03 CompletenessMatrix and StudentsTable components
- Export page shell ready for 08-04 ExportPanel and StudentDetailPage
- `useFilteredStudents` and URL params wired; pages need to consume hook and pass data to tables

## Self-Check: PASSED

- FOUND: web/src/lib/filters.ts
- FOUND: web/src/components/filters/StudentFilterBar.tsx
- FOUND: web/src/hooks/useFilteredStudents.ts
- FOUND: web/src/pages/MatrixPage.tsx
- FOUND: .planning/phases/08-dashboard-features/08-02-SUMMARY.md
- FOUND: d6020bb
- FOUND: c7ff48b
- FOUND: 4f6d7f3
- FOUND: d2f61d9

---
*Phase: 08-dashboard-features*
*Completed: 2026-06-24*
