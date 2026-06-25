---
phase: 07-admin-dashboard-shell
plan: 01
subsystem: ui
tags: [vite, react, tailwind, shadcn, vitest, tanstack-query, typescript]

requires:
  - phase: 06-rest-api
    provides: StudentListItem/StudentListResponse and run polling schemas for TypeScript mirrors
provides:
  - web/ Vite 8 + React 19 + Tailwind 4 + shadcn/ui scaffold with dev /api proxy
  - TypeScript API client with relative /api/v1 fetch helpers
  - Client-side cohort aggregation utilities with Vitest unit tests
affects: [07-03, 07-04, INFR-06, UI-01]

tech-stack:
  added: [vite@8, react@19, tailwindcss@4, shadcn/ui, @tanstack/react-query, react-router-dom, vitest, radix-ui]
  patterns: [two-process dev proxy, relative API URLs, client-side cohort aggregate D-04]

key-files:
  created:
    - web/package.json
    - web/vite.config.ts
    - web/src/lib/api.ts
    - web/src/lib/cohort-stats.ts
    - web/src/lib/cohort-stats.test.ts
    - web/src/components/ui/sidebar.tsx
    - web/vitest.config.ts
  modified: []

key-decisions:
  - "Package legitimacy checkpoint pre-approved; eight npm packages installed from official org repos"
  - "shadcn v4 nova preset with zinc baseColor; components copied to src/components/ui/"
  - "Health bands at 90/70 breakpoints for completePct and missing-docs tile coloring"
  - "fetchLatestImportRun/fetchLatestScanRun return null on 404 for D-16 empty states"

patterns-established:
  - "Pattern: relative /api/v1/* fetch URLs only — no VITE_API_URL env var (D-22)"
  - "Pattern: fetchAllStudents paginates with limit=200 until offset >= total (D-04)"
  - "Pattern: computeCohortStats parses N/6 score strings via split('/')[0] integer"

requirements-completed: [INFR-06, UI-01]

duration: 35min
completed: 2026-06-24
status: complete
---

# Phase 7 Plan 1: Frontend Scaffold Summary

**Vite 8 + React 19 SPA with Tailwind 4, shadcn/ui primitives, dev /api proxy, and tested cohort aggregation utilities mirroring Phase 6 API schemas**

## Performance

- **Duration:** 35 min
- **Started:** 2026-06-24T16:30:00Z
- **Completed:** 2026-06-24T17:05:00Z
- **Tasks:** 3
- **Files modified:** 27

## Accomplishments

- Greenfield `web/` directory with Vite 8, React 19, TypeScript, Tailwind 4, and shadcn/ui (card, sidebar, table, badge, skeleton, separator, button, tooltip, sheet, input)
- Dev server proxies `/api` to `http://127.0.0.1:8000` for two-process local workflow (D-22)
- TypeScript API client mirroring `StudentListItem`, `StudentListResponse`, `ImportRunResponse`, and `ScanRunResponse` with paginated `fetchAllStudents` and null-on-404 latest-run helpers
- Vitest unit tests for `computeCohortStats`, `getHealthBand`, and fetch helper contracts

## Task Commits

Each task was committed atomically:

1. **Task 1: Verify frontend npm packages** — pre-approved checkpoint (no commit; orchestrator approval received)
2. **Task 2: Scaffold Vite React SPA with Tailwind 4 and shadcn/ui** — `fdcd881` (feat)
3. **Task 3: API client types and cohort aggregation utilities** — `8e3b0a6` (test), `6f2a417` (feat)

**Plan metadata:** `0ffbf56` (docs: complete plan)

## Files Created/Modified

- `web/vite.config.ts` — React + Tailwind plugins, `@` alias, `/api` dev proxy
- `web/src/lib/api.ts` — TypeScript DTOs and fetch helpers for students and latest runs
- `web/src/lib/cohort-stats.ts` — `computeCohortStats`, `getHealthBand`, `getMissingDocsHealthBand`
- `web/src/lib/cohort-stats.test.ts` — Vitest behavior tests for aggregation and fetch contracts
- `web/src/App.tsx` — QueryClientProvider + BrowserRouter placeholder shell
- `web/src/components/ui/*.tsx` — shadcn primitives for dashboard layout in 07-04

## Decisions Made

- Package legitimacy checkpoint cleared via orchestrator pre-approval before npm install
- shadcn v4 CLI used nova/radix preset with zinc baseColor (components.json); theme CSS applied via `shadcn init -f --no-reinstall`
- Health band thresholds: ≥90% green, ≥70% amber, <70% red (D-03 discretion)
- `getMissingDocsHealthBand` applies same completePct thresholds (high complete implies low missing severity)

## Deviations from Plan

### Auto-fixed Issues

**1. [Rule 3 - Blocking] shadcn CLI wrote components to literal `@/` directory**
- **Found during:** Task 2 (shadcn component add)
- **Issue:** `npx shadcn add` created `web/@/components/ui/` instead of `web/src/components/ui/` due to alias path resolution on Windows
- **Fix:** Moved components and hooks to `src/`, created `src/lib/utils.ts`, re-ran `shadcn init -f --no-reinstall` to apply theme CSS
- **Files modified:** `web/src/components/ui/*`, `web/src/hooks/use-mobile.ts`, `web/src/index.css`
- **Verification:** `npm run build` succeeded
- **Committed in:** `fdcd881`

**2. [Rule 3 - Blocking] shadcn init required non-interactive flags**
- **Found during:** Task 2 (shadcn init)
- **Issue:** Default `shadcn init` prompts blocked executor (component library, preset, reinstall)
- **Fix:** Used `-t vite -b radix -p nova -y --css-variables -f --no-reinstall`
- **Files modified:** `web/components.json`, `web/src/index.css`, `web/package.json`
- **Verification:** Init completed; build passed
- **Committed in:** `fdcd881`

---

**Total deviations:** 2 auto-fixed (2 blocking)
**Impact on plan:** Required for shadcn component installation on Windows/non-interactive executor. No scope creep.

## Issues Encountered

- shadcn v4 interactive prompts require explicit flags (`-p nova`, `--no-reinstall`) in CI/executor context

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- `web/` builds to `dist/` via `npm run build`
- API types and cohort utilities ready for React Query hooks in 07-04
- 07-03 can wire `app.frontend()` and Docker web stage using this scaffold
- Run `cd web && npm run dev` alongside uvicorn for two-process dev

## Self-Check: PASSED

- FOUND: web/dist/index.html
- FOUND: web/vite.config.ts
- FOUND: web/src/lib/api.ts
- FOUND: web/src/lib/cohort-stats.ts
- FOUND: fdcd881
- FOUND: 8e3b0a6
- FOUND: 6f2a417

---
*Phase: 07-admin-dashboard-shell*
*Completed: 2026-06-24*
