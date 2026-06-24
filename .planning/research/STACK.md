# Stack Research

**Domain:** v2.0 Web Admin & API — FastAPI REST + React Bento SPA on existing SPCS CLI backend
**Researched:** 2026-06-23
**Confidence:** HIGH (backend/API/Docker); MEDIUM (frontend patch versions)

## Scope

This document covers **stack additions and changes only** for milestone v2.0. The following v1.0 stack is validated and unchanged:

| Layer | Keep as-is |
|-------|------------|
| Runtime | Python 3.12, uv, hatchling |
| CLI | Typer 0.26.7, Rich (transitive) |
| Data | SQLAlchemy 2.0.51, Alembic 1.18.4, psycopg 3.3.4, PostgreSQL 17 |
| Config | Pydantic 2.13.4, pydantic-settings 2.14.2 |
| Deploy | Docker Compose, multi-stage Dockerfile with uv |

## Recommended Stack

### Core Technologies (v2 additions)

| Technology | Version | Purpose | Why Recommended |
|------------|---------|---------|-----------------|
| **FastAPI** | 0.138.0 | REST API layer (`/api/v1/*`) | Shares Pydantic v2 with existing CSV schemas; same author ecosystem as Typer; OpenAPI docs for internal staff; **0.138.0 adds native `app.frontend()`** for SPA static serving without Nginx glue |
| **uvicorn** | 0.49.0 (`[standard]`) | ASGI HTTP server in Docker | Official FastAPI deployment server; `[standard]` adds httptools + uvloop for production throughput; single process is sufficient for school-admin concurrency |
| **Vite** | 8.1.0 | Frontend build tool | De facto React SPA toolchain (CRA sunset); fast HMR for local dev; outputs static `dist/` consumed by FastAPI |
| **React** | 19.2.7 | Admin SPA UI | Current stable line; pairs with Vite 8; no SSR needed for internal dashboard |
| **TypeScript** | 5.9.x | Frontend type safety | Catches API contract drift against OpenAPI-generated or hand-written types |
| **Tailwind CSS** | 4.x (`@tailwindcss/vite`) | Bento grid styling | CSS Grid utilities (`grid`, `col-span-*`, `row-span-*`) implement enterprise Bento layout without a layout library |
| **shadcn/ui** | registry (Radix primitives) | Dashboard components | Official Bento grid blocks; Card/Badge/Table match completeness-matrix UX; copy-in components, no runtime dependency lock-in |

### Supporting Libraries

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| **@vitejs/plugin-react** | 6.0.2 | Vite React/JSX support | Required Vite plugin; Fast Refresh in dev |
| **react-router-dom** | 7.6.x | SPA client routing | Dashboard routes (`/`, `/students/:id`); works with FastAPI `app.frontend()` SPA fallback |
| **@tanstack/react-query** | 5.101.1 | Server state / cache | Fetch student list, detail, trigger import/scan; stale-while-revalidate for dashboard tiles |
| **@tanstack/react-table** | 8.21.3 | Completeness matrix table | Sortable/filterable students × document types (UI-02, UI-03); **stay on v8 stable** — v9 is beta |
| **httpx** | ≥0.28 | API integration tests | FastAPI `TestClient` is built on Starlette; httpx useful for async test helpers and contract tests |
| **Starlette CORSMiddleware** | (via FastAPI) | Dev CORS | Only when Vite dev server (`:5173`) talks to uvicorn (`:8000`); **omit in production** (same origin) |

### Python Integration (no new ORM driver)

| Pattern | Choice | Rationale |
|---------|--------|-----------|
| DB sessions | **Sync** `SessionLocal` via `Depends(get_db)` | Existing `CompletenessService`, `StudentImportService`, `DocumentScanService` are sync; avoids asyncpg migration and dual-session bugs |
| Long operations | `BackgroundTasks` or `run_in_threadpool` | Import/scan triggers (API-03) block on filesystem + DB; run off request thread for POST endpoints that return job status |
| Response schemas | New modules under `src/spcs/schemas/` | Reuse field names from CSV Pydantic models; map service dataclasses (`CohortRow`, `ChecklistRow`) to API DTOs |
| Static assets | `app.frontend("/", directory="web/dist", check_dir=False)` | Register **after** `/api` routes; `check_dir=False` because frontend build stage may populate `dist` at image build time |

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| **Node.js** | Frontend build | 22 LTS in Docker frontend stage; 20+ minimum for Vite 8 |
| **npm** | Frontend package manager | Lockfile in `web/package-lock.json`; `npm ci` in Docker |
| **Vitest** | Frontend unit tests | Optional for v2; pairs with Vite |
| **Playwright** | E2E (optional) | Defer unless UAT requires browser automation |

## Installation

### Python (add to `pyproject.toml`)

```bash
# API layer — add to [project] dependencies
uv add "fastapi>=0.138.0" "uvicorn[standard]>=0.49.0"

# Dev — API tests
uv add --dev "httpx>=0.28"
```

**Do not add:** `asyncpg`, `python-multipart` (no file upload in v2 scope), `gunicorn` (uvicorn sufficient for single-container internal tool).

### Frontend (new `web/` directory)

```bash
npm create vite@latest web -- --template react-ts
cd web
npm install react@^19.2.7 react-dom@^19.2.7
npm install react-router-dom@^7.6.0 @tanstack/react-query@^5.101.1 @tanstack/react-table@^8.21.3
npm install -D vite@^8.1.0 @vitejs/plugin-react@^6.0.2 typescript@^5.9 tailwindcss@^4 @tailwindcss/vite@^4
npx shadcn@latest init
```

### Docker HTTP serving pattern

**Multi-stage Dockerfile (add frontend stage + copy dist):**

```dockerfile
# Stage: web
FROM node:22-bookworm-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npm run build

# Stage: builder (existing) — after COPY . .
COPY --from=web /web/dist /app/web/dist
```

**Entrypoint change** (`scripts/entrypoint.sh`):

```bash
uv run python -m spcs.bootstrap || exit 1
exec uv run uvicorn spcs.api.main:app --host 0.0.0.0 --port 8000
```

**Compose change** (`docker-compose.yml`):

```yaml
app:
  ports:
    - "${APP_PORT:-8000}:8000"
  # volumes unchanged — DATA_ROOT ro mount stays
```

**FastAPI app skeleton** (`src/spcs/api/main.py`):

```python
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from spcs.api.routes import router as api_router

app = FastAPI(title="SPCS Transcript API", version="2.0.0")
app.include_router(api_router, prefix="/api/v1")

if settings.cors_origins:  # dev only
    app.add_middleware(CORSMiddleware, allow_origins=settings.cors_origins, ...)

app.frontend("/", directory="web/dist", check_dir=False)
```

**Local dev (two processes):**

```json
// web/vite.config.ts — proxy API during HMR
server: { proxy: { "/api": "http://127.0.0.1:8000" } }
```

CLI remains available: `docker compose exec app uv run spcs report roster` (container runs uvicorn, exec opens second shell).

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| Vite + React SPA served by FastAPI | **Next.js 16** | Need SSR, edge middleware, or separate frontend team owning Node runtime in production |
| Sync SQLAlchemy in API | **asyncpg + AsyncSession** | API latency becomes bottleneck at high concurrency; willing to rewrite service layer |
| Single container (uvicorn + static) | **Nginx sidecar** | Multiple replicas, TLS termination, or CDN for static assets at scale |
| `app.frontend()` | **Manual `StaticFiles` + catch-all route** | Pre-0.138 FastAPI; more boilerplate, easier to mis-order routes |
| TanStack Table v8 | **TanStack Table v9 beta** | Willing to accept beta API churn for tree-shaking wins — not recommended for v2 ship |
| BackgroundTasks for import/scan | **Celery + Redis** | Long-running queued jobs, horizontal workers — overkill for school batch sizes |
| uvicorn single worker | **gunicorn + uvicorn workers** | >100 concurrent admin users — unlikely for SPCS |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| **Next.js for v2** | Milestone specifies React SPA; adds Node production runtime, RSC CVE surface, and split deploy complexity | Vite build → FastAPI `app.frontend()` |
| **asyncpg (v2)** | Forces async rewrite of 1,465 LOC services/tests; dual sync/async session risk | Sync `SessionLocal` + thread pool for blocking work |
| **Separate `web` Compose service in production** | Extra container, CORS, and networking for no benefit at this scale | Build `web/dist` into app image |
| **Nginx / Traefik (v2)** | Internal tool, single school, low traffic; adds ops burden | uvicorn on port 8000 |
| **Flask / Django REST** | Greenfield API on existing FastAPI/Typer/Pydantic stack | FastAPI |
| **Create React App** | Officially deprecated Feb 2025 | Vite |
| **Dedicated Bento layout library** | Tailwind Grid + shadcn Card covers UI-01 without dependency | CSS Grid utilities |
| **react-grid-layout** | Draggable widgets not in requirements | Static Bento grid |
| **Celery / Redis / RabbitMQ** | No background queue requirement; scan-on-demand | `BackgroundTasks` or sync POST |
| **python-multipart** | File upload explicitly out of scope (API triggers server-side paths) | JSON request bodies |
| **Elasticsearch / watchers** | Out of scope since v1 | Existing scan service |
| **GraphQL (Strawberry/Ariadne)** | REST requirements API-01–03; OpenAPI sufficient | FastAPI REST |
| **Separate auth framework (Auth0, etc.)** | Internal staff tool on school network; defer until requirement exists | Optional simple API key via settings |

## Stack Patterns by Variant

**Production (Docker Compose — target v2):**
- One `app` container: bootstrap → uvicorn → serves `/api/v1/*` + static SPA at `/`
- PostgreSQL unchanged; `DATA_ROOT` ro mount unchanged
- Because path operations register before `app.frontend()`, API routes never collide with SPA assets

**Development (host or devcontainer):**
- Terminal 1: `uv run uvicorn spcs.api.main:app --reload --port 8000`
- Terminal 2: `cd web && npm run dev` (Vite proxies `/api`)
- Because HMR requires Vite dev server, do not rely on `app.frontend()` locally until `npm run build` preview

**CLI coexistence (ENH-01 + OPS-01):**
- Typer CLI entry point unchanged (`spcs = spcs.cli:app`)
- New subcommand chains `import` then `scan` — no new dependencies
- `docker compose exec app uv run spcs …` works alongside running uvicorn

**API integration with existing services:**

```
HTTP Request
  → FastAPI route (src/spcs/api/routes/)
  → Depends(get_db) → SessionLocal
  → CompletenessService / StudentImportService / DocumentScanService
  → Pydantic response model
```

Reuse `completeness_status` view SQL via `CompletenessService` — do not duplicate query logic in routes.

## Version Compatibility

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| FastAPI 0.138.0 | Pydantic 2.13.4 (installed) | Already in pyproject.toml; no upgrade needed |
| FastAPI 0.138.0 | Python 3.12 | Requires Python ≥3.10 |
| uvicorn 0.49.0 | FastAPI 0.138.0 | ASGI 3 spec |
| Vite 8.1.0 | Node 20+ / 22 LTS | Vite 8 requires modern Node |
| React 19.2.7 | @vitejs/plugin-react 6.0.2 | Plugin declares peer `vite ^8.0.0` |
| @tanstack/react-query 5.101.1 | React 18+ / 19 | v5 stable line |
| @tanstack/react-table 8.21.3 | React 18+ / 19 | Do not adopt v9 beta for v2 ship |
| SQLAlchemy 2.0.51 (sync) | FastAPI sync routes | No URL scheme change; keep `postgresql+psycopg://` |
| PostgreSQL 17-bookworm | psycopg 3.3.4 | Unchanged from v1 |

## Repo Layout (v2 delta)

```
spcs-tsp/
├── pyproject.toml              # + fastapi, uvicorn
├── Dockerfile                  # + node web stage, COPY web/dist
├── docker-compose.yml          # + ports 8000
├── scripts/entrypoint.sh       # uvicorn instead of tail -f /dev/null
├── src/spcs/
│   ├── api/
│   │   ├── main.py             # FastAPI app + app.frontend()
│   │   ├── deps.py             # get_db, settings
│   │   └── routes/             # students, operations
│   ├── schemas/                # + api response models
│   ├── services/               # unchanged — consumed by API
│   └── cli.py                  # + import-and-scan (ENH-01)
└── web/                        # NEW — Vite React SPA
    ├── package.json
    ├── vite.config.ts
    ├── src/
    └── dist/                   # build output → copied into Docker image
```

## Sources

| Source | Verified | Confidence |
|--------|----------|------------|
| [PyPI: fastapi 0.138.0](https://pypi.org/project/fastapi/) | Version, `app.frontend()` in 0.138 release | HIGH |
| [FastAPI Frontend tutorial](https://fastapi.tiangolo.com/tutorial/frontend/) | SPA fallback, `check_dir=False`, route precedence | HIGH |
| [PyPI: uvicorn 0.49.0](https://pypi.org/project/uvicorn/) | ASGI server version | HIGH |
| [GitHub: vite v8.1.0](https://github.com/vitejs/vite/releases/tag/v8.1.0) | Vite current release | HIGH |
| [npm: @vitejs/plugin-react 6.0.2](https://www.npmjs.com/package/@vitejs/plugin-react) | Vite 8 peer dependency | HIGH |
| [TanStack Query 5.101.1 release](https://github.com/TanStack/query/releases/tag/release-2026-06-23-1001) | react-query version | HIGH |
| [npm: @tanstack/react-table 8.21.3](https://www.npmjs.com/package/@tanstack/react-table) | Stable table version | HIGH |
| Existing codebase: `src/spcs/db/session.py`, `services/completeness.py` | Sync session pattern | HIGH |
| [shadcn Bento grid blocks](https://ui.shadcn.com/blocks) | Bento layout reference | MEDIUM |

---
*Stack research for: SPCS v2.0 Web Admin & API milestone*
*Researched: 2026-06-23*
