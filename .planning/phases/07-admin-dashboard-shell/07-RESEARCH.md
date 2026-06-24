# Phase 7: Admin Dashboard Shell - Research

**Researched:** 2026-06-24
**Domain:** React SPA admin shell (Vite + shadcn/ui Bento grid) served by FastAPI `app.frontend()` with live REST API data
**Confidence:** HIGH

## Summary

Phase 7 greenfields the `web/` React SPA and wires it into the existing FastAPI + Docker stack. The backend from Phase 6 already exposes paginated `GET /api/v1/students` (roster with `score`, `status`, `missing_types`) and per-run polling at `GET /api/v1/import-runs/{id}` and `GET /api/v1/scan-runs/{id}`. Phase 7 adds: (1) `app.frontend()` static serving after API routers, (2) a Node multi-stage Docker build copying `web/dist`, (3) two read-only **latest-run** endpoints for the activity panel and last-scan tile, and (4) a dashboard-only SPA with left sidebar, hero Bento stat tiles, needs-attention preview table, and recent activity panel — all fed by React Query against live `/api/v1/*` endpoints (no mocks).

Client-side cohort aggregates (D-04) require paginating through the full roster (`limit` max 200 per request) and computing totals in the browser. This is acceptable for the expected school cohort size (~500–1000 students per Phase 6 pagination design) and avoids a dedicated stats API the user explicitly rejected.

Development uses the standard two-process pattern: Vite dev server (`:5173`) with `/api` proxy to uvicorn (`:8000`); production serves same-origin from port 8000 after `docker compose up --build`. No CORS middleware is needed in production. README still documents the pre-HTTP idle container pattern and needs updating alongside Phase 7.

**Primary recommendation:** Scaffold `web/` with Vite 8 + React 19 + Tailwind 4 + shadcn/ui (sidebar block + Card components), add latest-run read endpoints to `runs.py`, register `app.frontend("/", directory="web/dist", check_dir=False)` in `main.py`, extend Dockerfile with a cached Node build stage, and implement the dashboard as a single React Router route with React Query fetching relative `/api/v1/*` URLs.

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| SPA UI rendering (Bento grid, sidebar, tables) | Browser / Client | — | React components; no SSR in v2 |
| Static asset serving (`web/dist`) | API / Backend | — | FastAPI `app.frontend()` after `/api/v1/*` routers |
| Student roster + checklist reads | API / Backend | Database | Existing `CompletenessService` via Phase 6 routes |
| Latest import/scan run reads | API / Backend | Database | New thin queries on `import_runs` / `scan_runs` ORM |
| Cohort stat aggregation (totals, complete %) | Browser / Client | API (paginated source) | Locked decision D-04 — no stats endpoint |
| Preview list (top 10 lowest scores) | Browser / Client | API (paginated source) | Slice first 10 from roster already sorted lowest-first |
| Docker frontend build artifact | CDN / Static (build stage) | API image | Node stage → `COPY web/dist` into app image |
| Import/scan mutations | API / Backend | — | Deferred UI triggers (D-08); CLI/API only |
| Auth / RBAC | — (deferred ENH-04) | Network perimeter | No auth middleware this phase |

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Bento Tile Composition (UI-01)
- **D-01:** **Four core tiles** — Total students, Complete %, Missing docs count, Last scan time.
- **D-02:** **Hero Complete % layout** — Large 2×2 hero tile for Complete %; three smaller 1×1 tiles for total students, missing docs count, and last scan time.
- **D-03:** **Color-coded health** — Traffic-light thresholds on Complete % and Missing count tiles (e.g., ≥90% green, 70–89% amber, <70% red); planner sets exact breakpoints.
- **D-04:** **Client-side cohort aggregates** — Compute tile stats by fetching paginated `GET /api/v1/students` and aggregating in the browser; no dedicated stats/summary API endpoint this phase.

#### Navigation Shell (INFR-06, UI-01)
- **D-05:** **Left sidebar** — Fixed sidebar with app title; main content area holds Bento grid and panels (shadcn dashboard block pattern).
- **D-06:** **Dashboard-only nav in Phase 7** — Single active sidebar item "Dashboard"; Phase 8 adds Matrix, Students, Export nav items (no grayed-out placeholders now).
- **D-07:** **App title** — "SPCS Student Transcript System" in sidebar (user skipped title question; recommended default applied).
- **D-08:** **Header actions deferred** — No refresh, import, or scan trigger buttons in Phase 7 shell; operation triggers remain CLI/API-only until a later phase.

#### Home Page Depth
- **D-09:** **Preview list below tiles** — "Needs attention" table under the Bento grid (user skipped depth question; aligned with subsequent list-format answers).
- **D-10:** **Top 10 lowest scores** — Show student number, name, class, score (`present/6`), and missing types; sorted lowest-score-first (matches CLI/API roster order).
- **D-11:** **Read-only preview rows** — No row click or drill-down navigation in Phase 7; student detail routing deferred to Phase 8.
- **D-12:** **Guided empty state** — When no students exist, show friendly message with CLI guidance to run `import-and-scan` (docker compose exec example from README).

#### Recent Activity Panel (ROADMAP success criterion 2)
- **D-13:** **Last import + last scan** — Two activity cards showing the most recent run of each type with status and key metrics.
- **D-14:** **Wide panel placement** — Full-width card below the preview list with two columns: Last Import | Last Scan.
- **D-15:** **Metrics summary detail** — Import card: status, rows accepted/rejected (`success_count`/`error_count`), timestamp. Scan card: status, files linked, orphans found, timestamp.
- **D-16:** **Never-run placeholders** — Show "No import recorded yet" / "No scan recorded yet" when respective run tables are empty.
- **D-17:** **Minimal recent-run API** — Add read-only endpoints to fetch latest run per type (e.g., `GET /api/v1/import-runs/latest` and `GET /api/v1/scan-runs/latest`, or list-with-limit=1); required for Last scan tile and activity panel — not a new stats domain, extends existing run polling models.

#### Stack & Serving (Inherited — Not Re-discussed)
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

### Deferred Ideas (OUT OF SCOPE)

- **Completeness matrix (UI-02), search/filter (UI-03), CSV export (UI-04)** — Phase 8.
- **Sidebar placeholder nav items** — User chose dashboard-only nav; no "Coming soon" gray items.
- **Header refresh / import / scan buttons** — Deferred beyond Phase 7 shell (D-08).
- **Row click → student checklist** — Phase 8 drill-down (D-11).
- **Dedicated cohort stats API (`GET /stats/cohort`)** — User rejected; client-side aggregate instead (D-04).
- **RBAC / login (ENH-04)** — post-v2.0.
- **Drag-and-drop Bento widgets** — explicitly out of scope per FEATURES.md.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| INFR-06 | Docker Compose serves React admin dashboard accessible in browser | Node multi-stage Dockerfile + `app.frontend()` + existing `:8000` port; verified entrypoint already runs uvicorn after bootstrap |
| UI-01 | Admin web dashboard with enterprise Bento grid layout | shadcn/ui Card + Sidebar blocks, Tailwind CSS Grid `col-span`/`row-span` hero layout, live API data via React Query |
</phase_requirements>

## Project Constraints (from .cursor/rules/)

- **Docker required** — deployment and admin workflows run in Compose; frontend build artifact must land in app image `[CITED: .claude/.cursor/rules]`
- **Enterprise Bento grid layout** — CSS Grid + shadcn Card blocks, not a dedicated layout library `[CITED: .claude/.cursor/rules]`
- **Files on disk** — UI displays DB link state only; no file upload or filesystem writes `[CITED: .claude/.cursor/rules]`
- **GSD workflow** — phase work through GSD commands; this research artifact feeds the planner `[CITED: .claude/.cursor/rules]`
- No `.cursor/rules/` directory at repo root (verified by glob); project rules live at `.claude/.cursor/rules`

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| **Vite** | 8.1.0 | SPA build + dev server | De facto React toolchain; outputs `dist/` for FastAPI `[VERIFIED: npm registry]` |
| **React** | 19.2.7 | UI runtime | Current stable; pairs with Vite 8 `[VERIFIED: npm registry]` |
| **TypeScript** | 5.9.x | Frontend type safety | Catches API contract drift against Phase 6 schemas `[CITED: STACK.md]` |
| **Tailwind CSS** | 4.3.1 | Bento grid styling | CSS Grid utilities (`grid`, `col-span-*`, `row-span-*`) without layout library `[VERIFIED: npm registry]` |
| **@tailwindcss/vite** | 4.3.1 | Tailwind 4 Vite plugin | Official Tailwind 4 integration `[VERIFIED: npm registry]` |
| **shadcn/ui** | registry CLI | Dashboard components | Official sidebar + Card blocks; copy-in, no runtime lock-in `[CITED: ui.shadcn.com/docs/installation/vite]` |
| **@tanstack/react-query** | 5.101.1 | Server state / cache | Stale-while-revalidate for dashboard tiles and activity panel `[VERIFIED: npm registry]` |
| **react-router-dom** | 7.18.0 | SPA routing | Single Dashboard route now; Phase 8 adds routes `[VERIFIED: npm registry]` |
| **FastAPI** | ≥0.138.0 | API + static serving | `app.frontend()` native in 0.138; already in `pyproject.toml` `[CITED: fastapi.tiangolo.com/tutorial/frontend]` |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| **@vitejs/plugin-react** | 6.0.3 | Vite React/JSX + Fast Refresh | Required Vite plugin `[VERIFIED: npm registry]` |
| **lucide-react** | latest (shadcn dep) | Sidebar/icons | Installed with shadcn sidebar block |
| **Vitest** | latest | Component/unit tests | Optional per STACK.md and Claude's discretion |
| **@types/node** | latest | Path alias in vite.config | Required for `@/*` imports per shadcn Vite guide |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Vite + FastAPI `app.frontend()` | Next.js 16 | User locked D-18; Next adds Node prod runtime and SSR complexity |
| Client-side roster aggregate | `GET /stats/cohort` | User rejected dedicated stats API (D-04) |
| shadcn sidebar block | Hand-rolled sidebar | Reinvents accessible nav primitives; blocks are maintained |
| `react-grid-layout` | Tailwind CSS Grid | Drag-and-drop explicitly out of scope |

**Installation:**

```bash
# Frontend scaffold (from repo root)
npm create vite@latest web -- --template react-ts
cd web
npm install react@^19.2.7 react-dom@^19.2.7
npm install react-router-dom@^7.18.0 @tanstack/react-query@^5.101.1
npm install -D vite@^8.1.0 @vitejs/plugin-react@^6.0.3 typescript@^5.9 tailwindcss@^4 @tailwindcss/vite@^4 @types/node
npx shadcn@latest init
npx shadcn@latest add card sidebar table badge skeleton separator
```

**Version verification (2026-06-24):**

```bash
npm view vite version          # 8.1.0
npm view react version         # 19.2.7
npm view @tanstack/react-query version  # 5.101.1
npm view react-router-dom version       # 7.18.0
npm view tailwindcss version            # 4.3.1
```

## Package Legitimacy Audit

> All frontend packages are from official org repos with very high weekly downloads. Seam flagged `[SUS]` with reason `too-new` (recent publish dates) — not slopsquatting. Planner should add `checkpoint:human-verify` before first `npm ci` per project policy.

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| vite | npm | ~1 day | 143M/wk | github.com/vitejs/vite | SUS | Flagged — checkpoint before install |
| react | npm | ~3 wks | 152M/wk | github.com/facebook/react | SUS | Flagged — checkpoint before install |
| react-dom | npm | ~3 wks | 143M/wk | github.com/facebook/react | SUS | Flagged — checkpoint before install |
| react-router-dom | npm | ~1 wk | 43M/wk | github.com/remix-run/react-router | SUS | Flagged — checkpoint before install |
| @tanstack/react-query | npm | ~1 day | 59M/wk | github.com/TanStack/query | SUS | Flagged — checkpoint before install |
| @vitejs/plugin-react | npm | ~1 day | 65M/wk | github.com/vitejs/vite-plugin-react | SUS | Flagged — checkpoint before install |
| tailwindcss | npm | ~2 wks | 123M/wk | github.com/tailwindlabs/tailwindcss | SUS | Flagged — checkpoint before install |
| @tailwindcss/vite | npm | ~2 wks | 38M/wk | github.com/tailwindlabs/tailwindcss | SUS | Flagged — checkpoint before install |

**Postinstall scripts:** None on audited packages (verified via `npm view <pkg> scripts.postinstall`).

**Packages removed due to [SLOP] verdict:** none

**Packages flagged as suspicious [SUS]:** all eight npm packages above — planner inserts `checkpoint:human-verify` before `npm ci`

*shadcn/ui is installed via `npx shadcn@latest` CLI copying source files, not an npm dependency package.*

## Architecture Patterns

### System Architecture Diagram

```mermaid
flowchart TB
    subgraph Browser["Browser (Desktop)"]
        SPA["React SPA\nSidebar + Bento Dashboard"]
        RQ["React Query cache"]
        SPA --> RQ
    end

    subgraph DevOnly["Dev Only (:5173)"]
        Vite["Vite dev server\nproxy /api → :8000"]
    end

    subgraph AppContainer["Docker app container (:8000)"]
        Uvicorn["uvicorn"]
        API["FastAPI /api/v1/* routers"]
        Static["app.frontend()\nweb/dist"]
        Uvicorn --> API
        Uvicorn --> Static
    end

    subgraph Data["Data Layer"]
        PG[(PostgreSQL)]
        CS["CompletenessService"]
        IR["import_runs"]
        SR["scan_runs"]
    end

    Browser -->|"Production: same-origin /api/v1/*"| API
    Browser -->|"Production: GET /"| Static
    Browser -->|"Dev: HMR"| Vite
    Vite -->|"/api proxy"| API

    API --> CS
    API --> IR
    API --> SR
    CS --> PG
    IR --> PG
    SR --> PG
```

### Recommended Project Structure

```
web/
├── package.json
├── package-lock.json
├── vite.config.ts          # @ alias, tailwind plugin, /api proxy (dev)
├── tsconfig.json / tsconfig.app.json
├── index.html
├── components.json         # shadcn config
└── src/
    ├── main.tsx            # QueryClientProvider, BrowserRouter
    ├── App.tsx             # Layout shell
    ├── index.css           # @import "tailwindcss"
    ├── lib/
    │   ├── api.ts          # fetch helpers, types mirroring API schemas
    │   └── cohort-stats.ts # client-side aggregate from paginated roster
    ├── hooks/
    │   ├── useStudents.ts
    │   ├── useLatestImportRun.ts
    │   └── useLatestScanRun.ts
    ├── components/
    │   ├── ui/             # shadcn primitives (card, sidebar, table, …)
    │   ├── layout/
    │   │   ├── AppSidebar.tsx
    │   │   └── DashboardLayout.tsx
    │   └── dashboard/
    │       ├── StatTiles.tsx       # Bento hero + 3 tiles
    │       ├── NeedsAttentionTable.tsx
    │       └── RecentActivityPanel.tsx
    └── pages/
        └── DashboardPage.tsx

src/spcs/api/
├── main.py                 # + app.frontend()
└── routes/
    └── runs.py             # + latest-run GET endpoints
```

### Pattern 1: FastAPI SPA Serving (Route Precedence)

**What:** Register all `/api/v1` routers first, then `app.frontend()` for `web/dist`.
**When to use:** Production single-container same-origin serving (D-19).
**Example:**

```python
# Source: https://fastapi.tiangolo.com/tutorial/frontend/
from fastapi import FastAPI
from spcs.api.routes import health, operations, runs, students

app = FastAPI(title="SPCS Transcript API", version="2.0.0")
app.include_router(health.router, prefix="/api/v1")
app.include_router(students.router, prefix="/api/v1")
app.include_router(operations.router, prefix="/api/v1")
app.include_router(runs.router, prefix="/api/v1")

# dist populated at Docker build time — skip startup dir check
app.frontend("/", directory="web/dist", check_dir=False)
```

`fallback="auto"` (default) serves `index.html` for SPA client-side navigation while returning 404 for missing asset files `[CITED: fastapi.tiangolo.com/tutorial/frontend]`.

### Pattern 2: Latest-Run Read Endpoints

**What:** Thin DB query returning most recent run per type; 404 when table empty (UI shows D-16 placeholders).
**When to use:** Activity panel (D-13–D-15) and Last scan time tile (D-01).
**Example:**

```python
# Extend src/spcs/api/routes/runs.py
from sqlalchemy import select, desc

@router.get("/import-runs/latest", response_model=ImportRunResponse)
def get_latest_import_run(db: Session = Depends(get_db)) -> ImportRunResponse:
    run = db.scalar(select(ImportRun).order_by(desc(ImportRun.started_at)).limit(1))
    if run is None:
        raise HTTPException(status_code=404, detail="No import runs recorded")
    return ImportRunResponse.model_validate(run)

@router.get("/scan-runs/latest", response_model=ScanRunResponse)
def get_latest_scan_run(db: Session = Depends(get_db)) -> ScanRunResponse:
    run = db.scalar(select(ScanRun).order_by(desc(ScanRun.started_at)).limit(1))
    if run is None:
        raise HTTPException(status_code=404, detail="No scan runs recorded")
    return ScanRunResponse.model_validate(run)
```

**Recommendation for D-17:** Use dedicated `/latest` routes (above) rather than a generic list endpoint — clearer OpenAPI docs, matches existing `/{id}` pattern, and React Query can treat 404 as empty state.

**Recommendation for last-scan tile:** Read `completed_at` (fallback `started_at`) from `GET /api/v1/scan-runs/latest`, not roster aggregate — aligns with PITFALLS.md stale-data guidance.

### Pattern 3: Client-Side Cohort Aggregation (D-04)

**What:** Paginate entire roster, compute tile metrics in browser.
**When to use:** Dashboard stat tiles when no stats API exists.

```typescript
// Source: Phase 6 API contract + TanStack Query pagination guidance
// https://tanstack.com/query/latest/docs/framework/react/guides/paginated-queries

export async function fetchAllStudents(): Promise<StudentListItem[]> {
  const limit = 200; // API max per students.py
  let offset = 0;
  let total = Infinity;
  const items: StudentListItem[] = [];
  while (offset < total) {
    const res = await fetch(`/api/v1/students?limit=${limit}&offset=${offset}`);
    if (!res.ok) throw new Error(`Roster fetch failed: ${res.status}`);
    const page: StudentListResponse = await res.json();
    items.push(...page.items);
    total = page.total;
    offset += page.limit;
  }
  return items;
}

export function computeCohortStats(students: StudentListItem[]) {
  const total = students.length;
  const complete = students.filter((s) => s.status === "Complete").length;
  const completePct = total === 0 ? 0 : Math.round((complete / total) * 100);
  const missingDocs = students.reduce((sum, s) => {
    const present = Number.parseInt(s.score.split("/")[0] ?? "0", 10);
    return sum + (6 - present);
  }, 0);
  return { total, completePct, missingDocs };
}
```

Use `useQuery({ queryKey: ['students', 'all'], queryFn: fetchAllStudents })` once; derive stats and preview list (`students.slice(0, 10)`) from cached data.

### Pattern 4: shadcn Sidebar + Bento Grid Shell

**What:** Adapt `dashboard-01` or `sidebar-07` block — `SidebarProvider` + `AppSidebar` + `SidebarInset` main area `[CITED: ui.shadcn.com/blocks]`.
**Bento grid (desktop-first):**

```tsx
// Hero Complete % (2x2) + three 1x1 stat tiles
<div className="grid gap-4 md:grid-cols-4 md:grid-rows-2">
  <Card className="md:col-span-2 md:row-span-2">{/* Complete % hero */}</Card>
  <Card>{/* Total students */}</Card>
  <Card>{/* Missing docs */}</Card>
  <Card className="md:col-span-2">{/* Last scan time */}</Card>
</div>
```

**Health colors (recommended thresholds for D-03):** ≥90% green (`text-green-600`), 70–89% amber (`text-amber-600`), <70% red (`text-red-600`). Apply same complete% thresholds to missing-docs tile via derived health band.

### Pattern 5: Vite Dev Proxy (D-22)

```typescript
// Source: https://vite.dev/config/server-options.html#server-proxy
export default defineConfig({
  plugins: [react(), tailwindcss()],
  resolve: { alias: { "@": path.resolve(__dirname, "./src") } },
  server: {
    proxy: {
      "/api": "http://127.0.0.1:8000",
    },
  },
});
```

Use relative `/api/v1/...` fetch URLs in application code — no `VITE_API_URL` in production `[CITED: PITFALLS.md Pitfall 7]`.

### Pattern 6: Docker Multi-Stage Frontend Build

```dockerfile
# Add before existing builder stage
FROM node:22-bookworm-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# In final image stage, after COPY --from=builder:
COPY --from=web /web/dist /app/web/dist
```

Layer `package.json` + lockfile before sources to preserve npm cache on Python-only commits `[CITED: PITFALLS.md Pitfall 14]`.

### Anti-Patterns to Avoid

- **`app.frontend()` before API routers:** API paths return `index.html` — broken JSON fetches `[CITED: PITFALLS.md Pitfall 6]`
- **`VITE_API_URL=http://localhost:8000` in production build:** Breaks same-origin Docker deploy `[CITED: PITFALLS.md Pitfall 7]`
- **Mock data or `data.json` fixtures in production:** Violates D-20
- **Grayed-out Phase 8 nav items:** User explicitly rejected (D-06)
- **Dedicated stats endpoint:** User rejected (D-04)
- **CORS `allow_origins=["*"]` in production:** Unnecessary for same-origin; security risk on LAN `[CITED: PITFALLS.md Pitfall 8]`

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| SPA static serving + fallback routing | Custom `StaticFiles` + catch-all | `app.frontend()` | Route precedence, asset vs navigation 404 handling built-in `[CITED: fastapi.tiangolo.com/tutorial/frontend]` |
| Accessible sidebar/nav | Custom collapsible nav | shadcn `sidebar` block | Radix primitives, keyboard nav, maintained patterns |
| Server state caching/refetch | `useEffect` + `useState` | TanStack React Query | Stale-while-revalidate, deduped fetches, error/retry |
| Bento drag-and-drop layout | `react-grid-layout` | Tailwind CSS Grid static layout | Out of scope; static grid meets UI-01 |
| Cohort SQL aggregates in browser | New stats service | Paginate existing `GET /students` | User locked client-side aggregate (D-04) |
| Date/time formatting | Manual string concat | `Intl.DateTimeFormat` or `date-fns` (if already added by shadcn) | Locale-safe display for run timestamps |

**Key insight:** Phase 7 is a thin read-only presentation layer over Phase 6 API contracts. Custom backend logic should be limited to two latest-run queries; everything else is frontend composition.

## Common Pitfalls

### Pitfall 1: SPA Mount Shadows API Routes

**What goes wrong:** `GET /api/v1/students` returns `index.html`; React shows `SyntaxError: Unexpected token '<'`.
**Why it happens:** `app.frontend()` registered before API routers or wrong mount path.
**How to avoid:** Include all `/api/v1` routers first; integration test asserts JSON content-type on `/api/v1/students` after `app.frontend()` added.
**Warning signs:** Network tab shows HTML for API calls.

### Pitfall 2: Hardcoded API Base URL

**What goes wrong:** Production build calls `localhost:8000` from browser on school LAN.
**Why it happens:** `VITE_*` env baked at build time from dev setup.
**How to avoid:** Relative URLs only; Vite proxy for dev.
**Warning signs:** CORS errors in dev but "connection refused" in Docker production.

### Pitfall 3: Incomplete Roster Pagination for Aggregates

**What goes wrong:** Tile stats computed from first page only (50 students) while cohort has 800.
**Why it happens:** Forgetting to loop until `offset >= total`.
**How to avoid:** `fetchAllStudents()` loop; unit test with mocked multi-page responses.
**Warning signs:** Total students tile matches `limit` default exactly.

### Pitfall 4: Missing `web/dist` in Docker Image

**What goes wrong:** `docker compose up` serves API only; `/` returns 404.
**Why it happens:** Frontend build stage omitted or `COPY` path wrong.
**How to avoid:** Multi-stage build; smoke test `GET /` returns 200 HTML in integration test (with pre-built dist fixture or build in CI).
**Warning signs:** `web/dist` not in `.dockerignore` exclusion but missing from image.

### Pitfall 5: README / Quickstart Drift

**What goes wrong:** Admins follow README expecting idle container; miss browser URL.
**Why it happens:** README still says "no HTTP server" and `tail -f /dev/null` though `entrypoint.sh` already runs uvicorn.
**How to avoid:** Update README Quickstart with `http://localhost:8000` dashboard URL and dev two-process instructions.
**Warning signs:** README line 21–23 contradicts `scripts/entrypoint.sh`.

### Pitfall 6: Stale Completeness Without Scan Context

**What goes wrong:** Admin adds files on disk, refreshes browser, data unchanged — perceived bug.
**Why it happens:** API reads DB only; no scan ran.
**How to avoid:** Last scan time tile + activity panel surface `scan_runs.completed_at`; empty-state copy mentions scan requirement.
**Warning signs:** No timestamp anywhere on dashboard.

### Pitfall 7: Score Format Mismatch

**What goes wrong:** Complete % wrong if parsing assumes decimal instead of `4/6`.
**Why it happens:** API returns string score per Phase 4/6 contract.
**How to avoid:** Parse `score.split('/')[0]` as integer; mirror `tests/integration/test_api_students.py` `SCORE_PATTERN`.
**Warning signs:** Unit tests pass with mock `"0.67"` but fail against live API.

## Code Examples

### React Query Provider + Dashboard Route

```tsx
// Source: TanStack Query v5 docs pattern
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { BrowserRouter, Routes, Route } from "react-router-dom";
import { DashboardPage } from "@/pages/DashboardPage";
import { DashboardLayout } from "@/components/layout/DashboardLayout";

const queryClient = new QueryClient({
  defaultOptions: { queries: { staleTime: 30_000, retry: 1 } },
});

export function App() {
  return (
    <QueryClientProvider client={queryClient}>
      <BrowserRouter>
        <Routes>
          <Route element={<DashboardLayout />}>
            <Route path="/" element={<DashboardPage />} />
          </Route>
        </Routes>
      </BrowserRouter>
    </QueryClientProvider>
  );
}
```

### Empty State Copy (D-12)

```tsx
// Matches README import-and-scan example
<p className="text-muted-foreground">
  No students yet. Import a roster and scan documents:
</p>
<pre className="rounded-md bg-muted p-4 text-sm">
  docker compose exec app uv run spcs import-and-scan /app/data/templates/students.csv
</pre>
```

### Integration Test: API Precedence After Frontend

```python
# Extend tests/integration/ — build or fixture-copy minimal web/dist for CI
def test_api_students_returns_json_not_spa_html():
    response = client.get("/api/v1/students")
    assert response.status_code == 200
    assert "application/json" in response.headers.get("content-type", "")
```

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| Manual `StaticFiles` + catch-all route | `app.frontend()` | FastAPI 0.138.0 | Simpler SPA fallback; route precedence guaranteed |
| Create React App | Vite 8 | CRA deprecated Feb 2025 | Faster HMR; standard for new SPAs |
| Tailwind 3 PostCSS config | Tailwind 4 `@tailwindcss/vite` | Tailwind v4 | Single `@import "tailwindcss"` in CSS |
| CORS + absolute API URL in prod | Same-origin relative `/api` | v2 STACK decision | No CORS middleware in production container |

**Deprecated/outdated:**
- **CRA / `react-scripts`:** Use Vite `[CITED: STACK.md]`
- **Next.js for v2:** User locked Vite SPA (D-18)
- **Dedicated Bento layout npm package:** Use Tailwind Grid + shadcn Card

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Recommended health thresholds ≥90 / 70–89 / <70 for D-03 | Architecture Patterns | Minor visual tuning needed |
| A2 | "Missing docs count" = sum of per-student missing slots (6 − present) | Pattern 3 | Tile semantics wrong if user meant incomplete-student count |
| A3 | `GET /import-runs/latest` returns 404 when empty; UI maps to D-16 placeholder | Pattern 2 | Alternative 200 + null body would also work |
| A4 | Cohort ≤1000 students makes client-side full-roster fetch acceptable | Summary | Performance degradation; would need stats API or server filter |
| A5 | shadcn `dashboard-01` block adapts cleanly to Vite (blocks show Next.js paths) | Pattern 4 | Manual port of sidebar components may take extra time |

## Open Questions (RESOLVED)

1. **Vitest scope for Phase 7** — RESOLVED
   - What we know: STACK.md marks frontend tests optional; config has `nyquist_validation: true`.
   - Resolution: 07-01 Task 3 adds Vitest + `web/vitest.config.ts` with unit tests for `computeCohortStats` and `getHealthBand` only; pytest integration tests cover backend (`test_api_frontend.py`, `test_api_runs_latest.py`). No component/E2E Vitest scope this phase.
   - Plan reference: `07-01-PLAN.md` Task 3 (API client types and cohort aggregation utilities)

2. **README scope** — RESOLVED
   - What we know: README contradicts current entrypoint (uvicorn already runs).
   - Resolution: 07-03 Task 3 updates README Quickstart with `http://localhost:8000` dashboard URL, optional Vite two-process dev workflow, and removes idle-container (`tail -f /dev/null`) claims.
   - Plan reference: `07-03-PLAN.md` Task 3 (README browser URL and dev workflow docs)

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Node.js | `web/` build (local + Docker stage) | ✓ | v24.16.0 (host) | Node 22-bookworm-slim in Docker |
| npm | Frontend package install | ✓ | 11.13.0 | `npm ci` in Docker stage |
| Docker + Compose | INFR-06 production serve | ✓ | 29.3.1 / v5.1.1 | — |
| uv (host) | Local Python dev | ✗ | — | Use `docker compose exec` for Python commands |
| FastAPI / uvicorn | API + static serve | ✓ (in Docker image) | ≥0.138 per pyproject | — |
| PostgreSQL | API data | ✓ (Compose service) | 17-bookworm | — |
| Pre-built `web/dist` | `app.frontend()` at runtime | ✗ (not yet) | — | Created by Docker web stage or local `npm run build` |

**Missing dependencies with no fallback:**
- `web/` directory and `web/dist` build artifact (greenfield — created in this phase)

**Missing dependencies with fallback:**
- Host `uv` — use Docker exec for CLI/API local testing

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest ≥8.3 (backend); Vitest optional (frontend) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/integration/test_api_students.py -x -q` |
| Full suite command | `uv run pytest tests/ -q` |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INFR-06 | Browser can load SPA at `/` via Docker :8000 | integration | `pytest tests/integration/test_api_frontend.py -x` | ❌ Wave 0 |
| INFR-06 | `/api/v1/*` still returns JSON after `app.frontend()` | integration | `pytest tests/integration/test_api_frontend.py::test_api_precedence -x` | ❌ Wave 0 |
| INFR-06 | Latest import run endpoint | integration | `pytest tests/integration/test_api_runs_latest.py -x` | ❌ Wave 0 |
| INFR-06 | Latest scan run endpoint | integration | `pytest tests/integration/test_api_runs_latest.py -x` | ❌ Wave 0 |
| UI-01 | Cohort stats aggregate from paginated roster | unit (TS) | `cd web && npm test -- cohort-stats` | ❌ Wave 0 (optional) |
| UI-01 | Preview list uses lowest-score-first order | integration | Extend `test_api_students.py` parity + manual UAT | ✅ partial |

### Sampling Rate

- **Per task commit:** `uv run pytest tests/integration/test_api_runs_latest.py tests/integration/test_api_frontend.py -x -q` (once created)
- **Per wave merge:** `uv run pytest tests/ -q`
- **Phase gate:** Full suite green before `/gsd-verify-work`; manual browser check at `http://localhost:8000`

### Wave 0 Gaps

- [ ] `tests/integration/test_api_frontend.py` — SPA mount + API precedence (INFR-06)
- [ ] `tests/integration/test_api_runs_latest.py` — latest-run endpoints (D-17)
- [ ] `web/` scaffold with `package.json`, `vite.config.ts`, shadcn init
- [ ] Minimal `web/dist` fixture or CI build step for TestClient static tests
- [ ] Optional: `web/src/lib/cohort-stats.test.ts` + Vitest config

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|-----------------|
| V2 Authentication | no | Deferred ENH-04; no login this phase (D-21) |
| V3 Session Management | no | Stateless read-only dashboard |
| V4 Access Control | no (deferred) | Network perimeter; document in README |
| V5 Input Validation | yes (display layer) | React JSX auto-escapes API strings; no `dangerouslySetInnerHTML` |
| V6 Cryptography | no | No secrets in frontend; no new crypto |

### Known Threat Patterns for {stack}

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| XSS via student names / missing_types in table cells | Tampering → Info disclosure | React default escaping; no raw HTML injection |
| API data exposure on school LAN without auth | Info disclosure | Accept v2.0 scope (D-21); note network gate in docs per PITFALLS Pitfall 9 |
| CORS wildcard in dev leaking to prod | Info disclosure | No CORS middleware in production image; Vite proxy for dev only |
| Path traversal via new endpoints | Tampering | Latest-run endpoints are ID-less reads; no user-supplied paths |
| Student PII in browser devtools/network | Info disclosure | Expected for admin tool; no logging of full roster in frontend console |

## Sources

### Primary (HIGH confidence)

- [FastAPI Frontend tutorial](https://fastapi.tiangolo.com/tutorial/frontend/) — `app.frontend()`, `check_dir=False`, route precedence, SPA fallback
- [Vite server proxy](https://vite.dev/config/server-options.html#server-proxy) — dev `/api` proxy configuration
- [shadcn/ui Vite installation](https://ui.shadcn.com/docs/installation/vite) — Tailwind 4, `@/*` alias, init flow
- [shadcn/ui blocks](https://ui.shadcn.com/blocks) — `dashboard-01`, `sidebar-07` shell patterns
- Codebase: `src/spcs/api/routes/students.py`, `runs.py`, `main.py`, `Dockerfile`, `docker-compose.yml`, `scripts/entrypoint.sh`
- `.planning/phases/07-admin-dashboard-shell/07-CONTEXT.md` — locked decisions D-01–D-22

### Secondary (MEDIUM confidence)

- `.planning/research/STACK.md` — v2 frontend stack versions and Docker pattern
- `.planning/research/PITFALLS.md` — CORS, API URL, SPA mount, Dockerfile cache pitfalls
- [TanStack Query paginated queries](https://tanstack.com/query/latest/docs/framework/react/guides/paginated-queries) — multi-page fetch pattern

### Tertiary (LOW confidence)

- shadcn block file paths reference Next.js `app/` directory — require manual adaptation to Vite `src/pages/` layout

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — npm versions verified 2026-06-24; FastAPI pattern from official docs
- Architecture: HIGH — builds directly on shipped Phase 6 API contracts and locked CONTEXT decisions
- Pitfalls: HIGH — codebase-specific integration risks documented in PITFALLS.md and verified against live `main.py`

**Research date:** 2026-06-24
**Valid until:** 2026-07-24 (stable stack); re-check npm minors if >30 days
