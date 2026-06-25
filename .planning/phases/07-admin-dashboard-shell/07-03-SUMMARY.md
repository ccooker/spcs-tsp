---
phase: 07-admin-dashboard-shell
plan: 03
subsystem: infra
tags: [fastapi, docker, spa, vite, node22, integration-tests]

requires:
  - phase: 07-01
    provides: web/ Vite scaffold and package-lock for Docker npm ci
  - phase: 06-rest-api
    provides: /api/v1 routers and uvicorn entrypoint on port 8000
provides:
  - app.frontend SPA serving at / from web/dist (D-19)
  - Docker Node 22 multi-stage build copying web/dist into runtime image
  - Integration tests for API precedence and SPA index at root
  - README dashboard URL and optional Vite dev workflow
affects: [07-04, admin-dashboard-shell]

tech-stack:
  added: [FastAPI app.frontend, Docker node:22-bookworm-slim web stage]
  patterns: [API routers before SPA mount, same-origin production serving without CORS]

key-files:
  created:
    - tests/integration/test_api_frontend.py
    - tests/fixtures/web/dist/index.html
  modified:
    - src/spcs/api/main.py
    - Dockerfile
    - README.md

key-decisions:
  - "app.frontend after all /api/v1 routers — API JSON precedence over SPA fallback (D-19, T-07-06)"
  - "check_dir=False — dist built in Docker stage, not required at import time"
  - "No CORS middleware — production same-origin on port 8000 (D-22)"

patterns-established:
  - "Register app.frontend('/', directory='web/dist', check_dir=False) only after API routers"
  - "Docker web stage: COPY package.json+lockfile, npm ci, COPY sources, npm run build"
  - "Integration tests copy fixtures/web/dist to web/dist when host dist absent"

requirements-completed: [INFR-06]

duration: 18min
completed: 2026-06-24
status: complete
---

# Phase 7 Plan 03: SPA Serving & Docker Web Build Summary

**Same-origin SPA + API on port 8000 via app.frontend(), Node 22 Docker web stage, and integration tests proving API precedence**

## Performance

- **Duration:** 18 min
- **Started:** 2026-06-24T17:19:00Z
- **Completed:** 2026-06-24T17:37:00Z
- **Tasks:** 3
- **Files modified:** 5

## Accomplishments

- FastAPI serves built SPA at `/` while `/api/v1/*` returns JSON (integration-tested)
- Docker image builds frontend with `npm ci` + `npm run build` and copies `web/dist` into runtime
- README documents http://localhost:8000 dashboard URL and optional Vite dev two-process workflow

## Task Commits

Each task was committed atomically:

1. **Task 1: Register app.frontend and API precedence tests** — `3e766f1` (test), `45bfcbd` (feat)
2. **Task 2: Docker multi-stage frontend build** — `425c004` (feat)
3. **Task 3: README browser URL and dev workflow docs** — `88fc32e` (docs)

**Plan metadata:** `49af529` (docs: complete plan)

## Files Created/Modified

- `src/spcs/api/main.py` — `app.frontend()` after four API routers
- `tests/integration/test_api_frontend.py` — SPA mount and API precedence tests
- `tests/fixtures/web/dist/index.html` — minimal dist fixture (force-added; `dist/` gitignore)
- `Dockerfile` — Node 22 web build stage + COPY dist to runtime
- `README.md` — dashboard URL, dev workflow, auth scope note

## Decisions Made

- Used `/api/v1/health` for precedence test (no DB dependency vs students endpoint)
- Fixture autouse copies to `web/dist` at test module scope for TestClient runs without local build

## Deviations from Plan

None - plan executed exactly as written.

## Issues Encountered

- `tests/fixtures/web/dist/` matched root `.gitignore` `dist/` rule — force-added with `git add -f`
- Local Windows venv is WSL-linked (broken on native Windows) — tests run via Docker volume mount

## User Setup Required

None - no external service configuration required.

## Next Phase Readiness

- Docker image includes production SPA; browser can load dashboard at port 8000
- 07-04 can implement dashboard UI components against live same-origin API
- `web/dist` on host optional for pytest (fixture copy handles CI/TestClient)

## Self-Check: PASSED

- FOUND: src/spcs/api/main.py
- FOUND: tests/integration/test_api_frontend.py
- FOUND: tests/fixtures/web/dist/index.html
- FOUND: Dockerfile (node:22-bookworm-slim AS web)
- FOUND: 3e766f1, 45bfcbd, 425c004, 88fc32e

---
*Phase: 07-admin-dashboard-shell*
*Completed: 2026-06-24*
