---
phase: 07-admin-dashboard-shell
plan: 04
subsystem: ui
tags: [react, react-query, shadcn, tailwind, dashboard, bento-grid]

requires:
  - phase: 07-admin-dashboard-shell
    provides: Vite SPA scaffold, API client, cohort-stats utilities, shadcn UI components
provides:
  - Full admin dashboard home page at / with Bento stat tiles
  - Left sidebar navigation shell with dashboard-only nav
  - React Query hooks for roster and latest run endpoints
  - Needs-attention preview table and recent activity panel
affects: [08-completeness-matrix, 08-student-search, 08-csv-export]

tech-stack:
  added: []
  patterns:
    - "SidebarProvider + SidebarInset layout shell"
    - "React Query hooks with 404-as-empty for latest runs"
    - "Client-side cohort aggregation from paginated roster fetch"

key-files:
  created:
    - web/src/hooks/useStudents.ts
    - web/src/hooks/useLatestImportRun.ts
    - web/src/hooks/useLatestScanRun.ts
    - web/src/components/layout/AppSidebar.tsx
    - web/src/components/layout/DashboardLayout.tsx
    - web/src/components/dashboard/StatTiles.tsx
    - web/src/components/dashboard/NeedsAttentionTable.tsx
    - web/src/components/dashboard/RecentActivityPanel.tsx
    - web/src/pages/DashboardPage.tsx
  modified:
    - web/src/App.tsx

key-decisions:
  - "StatTiles calls useLatestScanRun internally for last scan tile cohesion"
  - "Missing docs health band derived from completePct via getMissingDocsHealthBand"
  - "Sidebar subtitle Admin Dashboard added per Claude discretion (D-07)"

patterns-established:
  - "Dashboard page wires useStudents once and passes roster props to StatTiles and NeedsAttentionTable"
  - "Latest-run hooks use retry false — 404 maps to null placeholder text"

requirements-completed: [UI-01, INFR-06]

duration: 12min
completed: 2026-06-24
status: complete
---

# Phase 7 Plan 4: Admin Dashboard Home Page Summary

**Enterprise Bento dashboard home with live React Query data — sidebar shell, traffic-light stat tiles, needs-attention table, and import/scan activity panel**

## Performance

- **Duration:** 12 min
- **Started:** 2026-06-24T00:00:00Z
- **Completed:** 2026-06-24T00:12:00Z
- **Tasks:** 3
- **Files modified:** 10

## Accomplishments

- Left sidebar with "SPCS Student Transcript System" title and single active Dashboard nav item
- Bento 2×2 hero Complete % tile plus total students, missing docs, and last scan tiles with traffic-light colors
- Needs-attention table showing top 10 lowest-score students (read-only, no drill-down)
- Recent activity panel with Last Import and Last Scan cards including never-run placeholders
- Guided empty state with README import-and-scan CLI command when roster is empty

## Task Commits

Each task was committed atomically:

1. **Task 1: Sidebar layout shell and React Query hooks** - `27bfb88` (feat)
2. **Task 2: Bento stat tiles with traffic-light health colors** - `042cb64` (feat)
3. **Task 3: Needs attention table, activity panel, and dashboard page** - `a535663` (feat)

## Files Created/Modified

- `web/src/hooks/useStudents.ts` - Full roster React Query hook with 30s stale time
- `web/src/hooks/useLatestImportRun.ts` - Latest import run hook (404 → null)
- `web/src/hooks/useLatestScanRun.ts` - Latest scan run hook (404 → null)
- `web/src/components/layout/AppSidebar.tsx` - Fixed sidebar with app title and Dashboard nav
- `web/src/components/layout/DashboardLayout.tsx` - SidebarProvider + SidebarInset + Outlet
- `web/src/components/dashboard/StatTiles.tsx` - Bento grid with cohort stats and health colors
- `web/src/components/dashboard/NeedsAttentionTable.tsx` - Top 10 preview table with empty state
- `web/src/components/dashboard/RecentActivityPanel.tsx` - Two-column import/scan activity cards
- `web/src/pages/DashboardPage.tsx` - Dashboard page composing all panels
- `web/src/App.tsx` - Routes wired through DashboardLayout

## Decisions Made

- StatTiles fetches latest scan run internally rather than receiving it as a prop (plan allowed either; internal hook chosen for cohesion)
- Added "Admin Dashboard" sidebar subtitle per Claude discretion in D-07
- Table rows use default React text escaping — no dangerouslySetInnerHTML (T-07-09 mitigation)

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

None

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Phase 7 UI-01 dashboard shell complete — administrators can open `/` for live cohort summary
- Phase 8 can add Matrix, Students, Export nav items and row drill-down using same hooks/API client
- No blockers; `npm run build` passes

## Self-Check: PASSED

- All 10 key files FOUND on disk
- Commits 27bfb88, 042cb64, a535663 verified in git log

---
*Phase: 07-admin-dashboard-shell*
*Completed: 2026-06-24*
