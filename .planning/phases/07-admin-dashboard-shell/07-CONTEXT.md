# Phase 7: Admin Dashboard Shell - Context

**Gathered:** 2026-06-24
**Status:** Ready for planning

<domain>
## Phase Boundary

Administrators can open a browser dashboard with an enterprise Bento grid layout fed by live REST API data and served via Docker Compose. Phase 7 delivers INFR-06 and UI-01 — new `web/` React SPA (Vite + TypeScript + Tailwind + shadcn/ui), multi-stage Docker build copying `web/dist` into the app image, FastAPI `app.frontend()` serving static assets at `/`, home dashboard with four summary stat tiles, a "Needs attention" student preview list, and a recent import/scan activity panel. No completeness matrix (UI-02), no search/filter (UI-03), no CSV export (UI-04), no row drill-down navigation, no header operation triggers (import/scan/refresh buttons), no RBAC/auth (ENH-04), no drag-and-drop widgets.

</domain>

<decisions>
## Implementation Decisions

### Bento Tile Composition (UI-01)
- **D-01:** **Four core tiles** — Total students, Complete %, Missing docs count, Last scan time.
- **D-02:** **Hero Complete % layout** — Large 2×2 hero tile for Complete %; three smaller 1×1 tiles for total students, missing docs count, and last scan time.
- **D-03:** **Color-coded health** — Traffic-light thresholds on Complete % and Missing count tiles (e.g., ≥90% green, 70–89% amber, <70% red); planner sets exact breakpoints.
- **D-04:** **Client-side cohort aggregates** — Compute tile stats by fetching paginated `GET /api/v1/students` and aggregating in the browser; no dedicated stats/summary API endpoint this phase.

### Navigation Shell (INFR-06, UI-01)
- **D-05:** **Left sidebar** — Fixed sidebar with app title; main content area holds Bento grid and panels (shadcn dashboard block pattern).
- **D-06:** **Dashboard-only nav in Phase 7** — Single active sidebar item "Dashboard"; Phase 8 adds Matrix, Students, Export nav items (no grayed-out placeholders now).
- **D-07:** **App title** — "SPCS Student Transcript System" in sidebar (user skipped title question; recommended default applied).
- **D-08:** **Header actions deferred** — No refresh, import, or scan trigger buttons in Phase 7 shell; operation triggers remain CLI/API-only until a later phase.

### Home Page Depth
- **D-09:** **Preview list below tiles** — "Needs attention" table under the Bento grid (user skipped depth question; aligned with subsequent list-format answers).
- **D-10:** **Top 10 lowest scores** — Show student number, name, class, score (`present/6`), and missing types; sorted lowest-score-first (matches CLI/API roster order).
- **D-11:** **Read-only preview rows** — No row click or drill-down navigation in Phase 7; student detail routing deferred to Phase 8.
- **D-12:** **Guided empty state** — When no students exist, show friendly message with CLI guidance to run `import-and-scan` (docker compose exec example from README).

### Recent Activity Panel (ROADMAP success criterion 2)
- **D-13:** **Last import + last scan** — Two activity cards showing the most recent run of each type with status and key metrics.
- **D-14:** **Wide panel placement** — Full-width card below the preview list with two columns: Last Import | Last Scan.
- **D-15:** **Metrics summary detail** — Import card: status, rows accepted/rejected (`success_count`/`error_count`), timestamp. Scan card: status, files linked, orphans found, timestamp.
- **D-16:** **Never-run placeholders** — Show "No import recorded yet" / "No scan recorded yet" when respective run tables are empty.
- **D-17:** **Minimal recent-run API** — Add read-only endpoints to fetch latest run per type (e.g., `GET /api/v1/import-runs/latest` and `GET /api/v1/scan-runs/latest`, or list-with-limit=1); required for Last scan tile and activity panel — not a new stats domain, extends existing run polling models.

### Stack & Serving (Inherited — Not Re-discussed)
- **D-18:** **Vite + React 19 + TypeScript + Tailwind 4 + shadcn/ui** — per STACK.md and PROJECT.md; not Next.js.
- **D-19:** **FastAPI `app.frontend()`** — Serve built SPA at `/` after `/api/v1/*` routes; multi-stage Dockerfile copies `web/dist` into app image.
- **D-20:** **Live API data only** — React Query fetches real endpoints; no mock fixtures in production build.
- **D-21:** **No auth in v2.0** — Internal staff tool on trusted network; RBAC deferred (ENH-04).
- **D-22:** **Dev two-process pattern** — Vite dev server with `/api` proxy to uvicorn `:8000`; production uses single-container same-origin serving.

### Claude's Discretion
- Exact green/amber/red threshold percentages for D-03.
- shadcn block selection, Tailwind grid `col-span`/`row-span` values, and responsive breakpoints (desktop-first per ROADMAP).
- React Query keys, pagination loop for full-roster aggregate, and loading/error skeleton states.
- Exact recent-run endpoint paths and whether "latest" is one route or ordered list with `limit=1`.
- Whether "Last scan time" tile reads from latest scan run endpoint or derived from roster aggregate.
- Docker frontend stage (Node 22), `npm ci`, and Compose port/docs updates beyond existing `:8000` exposure.
- Vitest/component tests scope (optional per STACK.md).
- Sidebar subtitle ("Admin Dashboard") and typography scale.

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements & Roadmap
- `.planning/REQUIREMENTS.md` — INFR-06, UI-01; out-of-scope (no upload, no RBAC)
- `.planning/ROADMAP.md` — Phase 7 goal, success criteria (Docker URL, Bento grid, live API, desktop navigation)
- `.planning/PROJECT.md` — v2.0 stack (FastAPI + React SPA), Bento grid preference, build order

### Prior Phase Context
- `.planning/phases/06-rest-api/06-CONTEXT.md` — API shapes, async 202 + poll, no frontend in Phase 6, `/api/v1/*` prefix
- `.planning/phases/04-completeness-operations/04-CONTEXT.md` — Cohort score `4/6`, status Complete/Incomplete, lowest-score-first sort, missing type display names

### Research & Architecture
- `.planning/research/STACK.md` — Vite 8, React 19, Tailwind 4, shadcn Bento blocks, `app.frontend()`, Docker multi-stage, React Query, repo layout `web/`
- `.planning/research/FEATURES.md` — Bento summary tiles (total, complete %, missing, last scan), recent activity guidance
- `.planning/research/ARCHITECTURE.md` — Layered monolith, API → services pattern
- `.planning/research/PITFALLS.md` — CORS dev-only, route ordering before SPA fallback

### Live API & Models (Phase 7 consumers)
- `src/spcs/api/main.py` — Add `app.frontend()` after routers (currently API-only)
- `src/spcs/api/routes/students.py` — `GET /students` paginated roster for tiles + preview list
- `src/spcs/api/routes/runs.py` — Extend with latest-run read endpoints for activity panel
- `src/spcs/schemas/api/students.py` — `StudentListItem`, score/status/missing_types fields
- `src/spcs/schemas/api/runs.py` — `ImportRunResponse`, `ScanRunResponse` field shapes for activity cards
- `src/spcs/models/import_runs.py` — Import run audit columns
- `src/spcs/models/scan_runs.py` — Scan run audit columns
- `docker-compose.yml` — Port 8000 already exposed; serves SPA + API after Phase 7
- `Dockerfile` — Add Node web build stage per STACK.md
- `README.md` — CLI import-and-scan example for empty-state guidance (D-12)

### External Design Reference
- [shadcn Bento grid blocks](https://ui.shadcn.com/blocks) — Layout reference for enterprise dashboard aesthetic (MEDIUM confidence per STACK.md)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`GET /api/v1/students`:** Paginated roster with score, status, missing_types — sole data source for D-04 tile aggregates and D-10 preview list.
- **`ImportRun` / `ScanRun` models + response schemas:** Field set for D-15 activity cards; extend routes for latest-run queries (D-17).
- **Phase 6 FastAPI app:** Routers registered at `/api/v1`; add `app.frontend()` without disturbing API route precedence.
- **Docker Compose + entrypoint:** HTTP already on port 8000 with healthcheck; add frontend build artifact to image.

### Established Patterns
- **Roster sort/filter semantics:** Lowest-score-first, optional class/year filters — preview list should mirror API default (no filters on home page).
- **Sync services behind API:** Dashboard is read-only this phase; no new service layer for aggregates.
- **No auth middleware:** SPA calls same-origin `/api/v1/*` without tokens.
- **CLI remains primary for mutations:** Import/scan/workflow POST endpoints exist but UI triggers deferred (D-08).

### Integration Points
- **New `web/` directory** — Vite React SPA, Tailwind, shadcn components, React Router (single Dashboard route), React Query provider.
- **`src/spcs/api/main.py`** — `app.frontend("/", directory="web/dist", check_dir=False)` after API routers.
- **`Dockerfile`** — Node stage builds `web/dist`, copied into app image.
- **`src/spcs/api/routes/runs.py`** — Latest-run read endpoints for activity panel and last-scan tile.
- **Phase 8** — Adds nav items, matrix view, search/filter, export, and row drill-down consuming same API.

</code_context>

<specifics>
## Specific Ideas

- Enterprise Bento aesthetic: one hero Complete % tile with three supporting stat tiles — dense but scannable for registrars.
- Color thresholds give at-a-glance cohort health without opening the Phase 8 matrix.
- "Needs attention" preview surfaces the same students CLI admins see first (lowest score) in the browser.
- Recent activity panel mirrors what admins care about after a refresh: did import succeed, did scan link files.

</specifics>

<deferred>
## Deferred Ideas

- **Completeness matrix (UI-02), search/filter (UI-03), CSV export (UI-04)** — Phase 8.
- **Sidebar placeholder nav items** — User chose dashboard-only nav; no "Coming soon" gray items.
- **Header refresh / import / scan buttons** — Deferred beyond Phase 7 shell (D-08).
- **Row click → student checklist** — Phase 8 drill-down (D-11).
- **Dedicated cohort stats API (`GET /stats/cohort`)** — User rejected; client-side aggregate instead (D-04).
- **RBAC / login (ENH-04)** — post-v2.0.
- **Drag-and-drop Bento widgets** — explicitly out of scope per FEATURES.md.

</deferred>

---

*Phase: 7-Admin Dashboard Shell*
*Context gathered: 2026-06-24*
