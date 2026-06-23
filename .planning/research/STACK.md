# Stack Research

**Domain:** Docker-based student transcript/document management (internal school admin tool)
**Researched:** 2026-06-21
**Confidence:** HIGH (core backend/database); MEDIUM (future frontend specifics)

## Recommended Stack

### Core Technologies

| Technology | Version | Purpose | Why Recommended | Confidence |
|------------|---------|---------|-----------------|------------|
| **Python** | 3.12.x | Application runtime | Best fit for batch CSV import, filesystem scanning, and PostgreSQL tooling in one codebase; mature Docker images (`python:3.12-slim-bookworm`); avoids splitting v1 CLI and future API across languages | HIGH |
| **Typer** | 0.26.7 | v1 CLI (`import`, `scan`, `report`) | Same ecosystem as FastAPI (tiangolo); typed CLI with minimal boilerplate; ideal for Docker one-shot/batch jobs before web UI exists | HIGH |
| **FastAPI** | 0.138.0 | Future REST API | De facto standard for typed Python APIs; shares Pydantic models with CSV import; async-ready when admin UI arrives; OpenAPI docs free for internal staff tools | HIGH |
| **SQLAlchemy** | 2.0.51 | ORM + query layer | Production standard with PostgreSQL; 2.x style is current; supports sync (v1 CLI) and async (future API) from same models | HIGH |
| **psycopg** | 3.3.4 (`psycopg[binary]`) | PostgreSQL driver (sync) | Successor to psycopg2; SQLAlchemy 2 `postgresql+psycopg` dialect; no system libpq required with `[binary]`; right for batch import/scan jobs | HIGH |
| **Alembic** | 1.18.4 | Schema migrations | Official SQLAlchemy migration tool; version-controlled DDL for student/document tables | HIGH |
| **Pydantic** | 2.13.4 | CSV row validation, API schemas | Validates extended student fields at import boundary; single model definition for CLI + future API | HIGH |
| **pydantic-settings** | 2.14.2 | Config from env/Docker | Loads `DATABASE_URL`, `STUDENT_DATA_ROOT`, etc. from Compose env; security patch current as of June 2026 | HIGH |
| **PostgreSQL** | 17.10 (`postgres:17.10-bookworm`) | Primary datastore | Required by project; PG 17 keeps standard `/var/lib/postgresql/data` volume mount (PG 18 changed PGDATA to `/var/lib/postgresql/18/docker` — unnecessary migration risk for v1) | HIGH |
| **Docker Compose** | v2 plugin (Compose Spec) | Local + deployment orchestration | Standard for multi-service Postgres + app + future web; bind-mount `data/Student/` read-only into scan service | HIGH |
| **uv** | 0.11.23 | Dependency/project management | Replaces pip+Poetry+venv; 10–100× faster installs; lockfile for reproducible Docker builds; same Astral ecosystem as Ruff | HIGH |

### Supporting Libraries

| Library | Version | Purpose | When to Use | Confidence |
|---------|---------|---------|-------------|------------|
| **stdlib `csv`** | (built-in) | Parse student CSV | v1 import — structured rows, no analytics; lighter and clearer than pandas for this domain | HIGH |
| **pathlib / glob** | (built-in) | Scan `data/Student/` subfolders | v1 file discovery by `{student_number}` naming conventions | HIGH |
| **asyncpg** | 0.31.0 | Async PostgreSQL driver | Phase 2+ when FastAPI endpoints serve the admin UI; use `postgresql+asyncpg` with `AsyncSession` | HIGH |
| **httpx** | ≥0.28 | API test client | Future FastAPI integration tests | MEDIUM |
| **pytest** | ≥8.3 | Test runner | Unit tests for import/scan logic, integration tests against Postgres | HIGH |
| **Ruff** | 0.15.18 | Lint + format | Single dev tool replacing flake8/black/isort; pairs with uv | HIGH |

### Future Web Admin UI (post-v1)

| Technology | Version | Purpose | Why Recommended | Confidence |
|------------|---------|---------|-----------------|------------|
| **Next.js** | ≥16.0.7 | Admin SPA/SSR framework | Current stable generation (supersedes 15); App Router, API route proxy to FastAPI; **minimum 16.0.7** for CVE-2025-66478 (RSC RCE) | MEDIUM |
| **React** | ≥19.2.1 | UI library | Bundled with Next.js 16; **minimum 19.2.1** for CVE-2025-55182 (RSC RCE) | MEDIUM |
| **TypeScript** | 5.x | Frontend type safety | Standard for admin dashboards; catches API contract drift | HIGH |
| **Tailwind CSS** | v4 | Styling | Utility-first; CSS Grid for Bento layouts without extra layout framework | MEDIUM |
| **shadcn/ui** | latest registry | Component library | Enterprise admin look; official Bento grid blocks; accessible primitives | MEDIUM |
| **TanStack Table** | v8 | Student/document data tables | Sortable/filterable missing-file reports; standard with shadcn admin templates | MEDIUM |

**Bento grid approach:** Use Tailwind CSS Grid (`grid`, `col-span-*`, `row-span-*`) with shadcn Card components — no dedicated Bento library required for v1 admin dashboard. Defer `react-grid-layout` unless draggable widgets become a requirement.

### Development Tools

| Tool | Purpose | Notes |
|------|---------|-------|
| **uv** | Lock deps, run scripts, pin Python | `uv sync`, `uv run typer`; use in Dockerfile multi-stage build |
| **Ruff** | Lint/format Python | `ruff check`, `ruff format`; pre-commit hook |
| **pytest + testcontainers** | Integration tests | Spin real Postgres in CI; optional for v1 if Compose-based test script suffices |
| **Docker Compose profiles** | Service separation | `db`, `cli` (import/scan), `api` (future), `web` (future) |

## Installation

```bash
# Bootstrap project (recommended)
uv init spcs-tsp
cd spcs-tsp
uv python pin 3.12

# Core runtime
uv add "fastapi>=0.138.0" "typer>=0.26.7" "sqlalchemy>=2.0.51" \
  "psycopg[binary]>=3.3.4" "alembic>=1.18.4" \
  "pydantic>=2.13.4" "pydantic-settings>=2.14.2"

# Dev dependencies
uv add --dev "pytest>=8.3" "ruff>=0.15.18" "httpx>=0.28"

# Future API phase (add when building REST layer)
uv add "asyncpg>=0.31.0" "uvicorn[standard]>=0.49.0"

# Future web admin (separate package.json in web/)
# npx create-next-app@latest web --typescript --tailwind --app
```

**Docker Compose service sketch:**

```yaml
services:
  db:
    image: postgres:17.10-bookworm
    volumes:
      - pgdata:/var/lib/postgresql/data
    environment:
      POSTGRES_DB: spcs
      POSTGRES_USER: spcs
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD}

  app:
    build: .
    depends_on:
      db:
        condition: service_healthy
    volumes:
      - ./data/Student:/data/Student:ro
    environment:
      DATABASE_URL: postgresql+psycopg://spcs:${POSTGRES_PASSWORD}@db:5432/spcs
      STUDENT_DATA_ROOT: /data/Student
    command: ["uv", "run", "spcs", "scan"]  # or import, report
```

## Alternatives Considered

| Recommended | Alternative | When to Use Alternative |
|-------------|-------------|-------------------------|
| Python + FastAPI + Typer | **Node.js + NestJS + Prisma** | Team is exclusively TypeScript and rejects Python; accept weaker batch CSV/filesystem ergonomics |
| Python + FastAPI + Typer | **Django + Django REST Framework** | Need built-in admin CRUD immediately; heavier than needed for v1 scan/link module |
| psycopg 3 (sync) | **asyncpg only from day one** | If skipping CLI phase and building API-first; adds async complexity to simple batch jobs |
| stdlib csv + Pydantic | **pandas** | CSV has messy encoding, inconsistent columns, or requires data cleaning/transforms before load |
| PostgreSQL 17 | **PostgreSQL 18** | Greenfield with ops comfortable migrating volume mounts to `/var/lib/postgresql`; need PG 18 features |
| uv | **Poetry** | Existing org standard on Poetry; otherwise uv is faster and simpler |
| Next.js 16 + shadcn | **Vite + React SPA** | Simpler static admin with no SSR; lose Next.js ecosystem integrations |
| SQLAlchemy 2 | **Raw SQL / psycopg only** | Never — schema will evolve; migrations are non-negotiable |

## What NOT to Use

| Avoid | Why | Use Instead |
|-------|-----|-------------|
| **psycopg2 / psycopg2-binary** | Legacy driver; SQLAlchemy and Django steer new projects to psycopg 3 | `psycopg[binary]>=3.3.4` |
| **Pydantic v1** | EOL patterns; incompatible with current FastAPI | Pydantic 2.13.x |
| **pandas (v1 default)** | Heavy dependency (~50MB+) for straightforward rectangular CSV import; adds memory overhead in Docker | stdlib `csv` + Pydantic models |
| **MongoDB / document DB** | Relational student records, join-heavy missing-file queries, and CSV import map naturally to SQL | PostgreSQL (required) |
| **Celery / Redis queue (v1)** | No background job requirement; batch scan-on-demand is sufficient | Typer CLI invoked via Compose or cron |
| **filesystem watchers (watchdog)** | Explicitly out of scope; batch scan is simpler and predictable for school IT | On-demand `scan` command |
| **Elasticsearch** | No full-text search requirement; filename conventions drive discovery | PostgreSQL + filepath columns |
| **Flask** | Less structure for typed API evolution; FastAPI is strictly better for this roadmap | FastAPI |
| **PostgreSQL 18 (for now)** | Official image changed default PGDATA to versioned path (`/var/lib/postgresql/18/docker`); breaks tutorials and existing Compose patterns | `postgres:17-bookworm` until deliberate upgrade |
| **Alpine-based Python/Postgres images (v1)** | musl compatibility issues with psycopg binary wheels; slim Debian is safer | `*-slim-bookworm` / `*-bookworm` |
| **typer-cli package** | Deprecated; functionality merged into `typer` | `typer>=0.26.7` only |
| **Custom REST framework** | No justification for greenfield internal tool | FastAPI |

## Stack Patterns by Variant

**If v1 is CLI-only (current scope):**
- Single Python package with Typer entry point (`spcs import`, `spcs scan`, `spcs report`)
- Sync SQLAlchemy + `postgresql+psycopg` — no event loop, straightforward batch transactions
- Docker Compose: `db` + `app` (one-shot or manual `docker compose run app spcs scan`)
- Because batch import/scan is I/O-bound on filesystem + DB, sync code is simpler and equally fast

**If adding REST API (phase 2):**
- Add FastAPI service in same repo (`src/api/`) sharing SQLAlchemy models and Pydantic schemas
- Add `asyncpg` + `AsyncSession` for API handlers; keep sync path for CLI or unify on async with `asyncio.run()` in Typer
- Add `uvicorn[standard]` as ASGI server behind Compose
- Because admin UI needs concurrent reads while scans may run, separate API process from batch CLI

**If building enterprise Bento admin UI (phase 3):**
- Next.js 16 app in `web/` consuming FastAPI OpenAPI spec
- CSS Grid Bento dashboard: student overview tiles, missing-document heatmap, category counts
- shadcn/ui Card + Badge for document status per category (Picture, Academic, ECA, Reference, Testimonial, Transcript)
- Because internal staff tool on Windows + Docker, serve web via Compose profile; no CDN required

**If CSV sources are messy (encoding, extra columns, Excel exports):**
- Add `pandas>=2.2` as optional import path with `--engine pandas` flag
- Add `openpyxl` only if `.xlsx` sources appear
- Because school exports may come from Excel, plan for this in import phase not v1 core

## Version Compatibility

| Package A | Compatible With | Notes |
|-----------|-----------------|-------|
| Python 3.12.x | FastAPI 0.138, Typer 0.26, SQLAlchemy 2.0.51 | All require Python ≥3.10; pin 3.12 for stability |
| FastAPI 0.138 | Pydantic 2.13.x | FastAPI 0.100+ requires Pydantic v2 |
| SQLAlchemy 2.0.51 | Alembic 1.18.4, psycopg 3.3.4 | Alembic requires SQLAlchemy ≥1.4; use 2.x style `mapped_column` |
| psycopg 3.3.4 | PostgreSQL 17.10 | Supports PG 10–18; driver verified against PG 17 |
| asyncpg 0.31.0 | PostgreSQL 17.10 | Add in API phase; do not mix sync/async sessions in same request |
| pydantic-settings 2.14.2 | Pydantic 2.13.x | Must stay on same major; ≥2.14.2 for secrets symlink security fix |
| Next.js ≥16.0.7 | React ≥19.2.1, Tailwind v4 | Match versions from create-next-app template; patch floor for RSC CVEs (Dec 2025) |
| uvicorn 0.49.0 | FastAPI 0.138, Python ≥3.10 | ASGI server for API phase; use `[standard]` extra for httptools + uvloop |
| uv 0.11.x | Ruff 0.15.x | Both Astral; use `uv add --dev ruff` |

**SQLAlchemy connection URLs:**

| Context | URL scheme | Example |
|---------|------------|---------|
| v1 CLI (sync) | `postgresql+psycopg://` | `postgresql+psycopg://spcs:pass@db:5432/spcs` |
| API (async) | `postgresql+asyncpg://` | `postgresql+asyncpg://spcs:pass@db:5432/spcs` |

## Architecture Alignment

```
┌─────────────────────────────────────────────────────────┐
│  Docker Compose                                         │
│  ┌──────────────┐  ┌──────────────┐  ┌──────────────┐  │
│  │  postgres:17 │  │  app (Python)│  │  web (future)│  │
│  │  bookworm    │◄─┤  Typer CLI   │  │  Next.js 16  │  │
│  │              │  │  FastAPI     │◄─┤  shadcn/ui   │  │
│  └──────────────┘  └──────┬───────┘  └──────────────┘  │
│                           │ ro mount                    │
│                    ┌──────▼───────┐                     │
│                    │ data/Student/│                     │
│                    │ Picture/     │                     │
│                    │ Academic/... │                     │
│                    └──────────────┘                     │
└─────────────────────────────────────────────────────────┘
```

**Recommended repo layout:**

```
spcs-tsp/
├── pyproject.toml          # uv-managed
├── alembic/                # migrations
├── src/spcs/
│   ├── models/             # SQLAlchemy
│   ├── schemas/            # Pydantic (CSV + API)
│   ├── import/             # CSV loader
│   ├── scan/               # filesystem linker
│   ├── cli.py              # Typer app
│   └── api/                # FastAPI (stub → full)
├── docker-compose.yml
├── Dockerfile
├── data/Student/           # volume mount (existing)
└── web/                    # Next.js (future)
```

## Sources

| Source | Verified | Confidence |
|--------|----------|------------|
| [PyPI: fastapi 0.138.0](https://pypi.org/project/fastapi/) | Version, Python ≥3.10 | HIGH |
| [PyPI: typer 0.26.7](https://pypi.org/project/typer/) | Version; typer-cli deprecated | HIGH |
| [PyPI: sqlalchemy 2.0.51](https://github.com/sqlalchemy/sqlalchemy/releases/tag/rel_2_0_51) | Latest 2.0.x release | HIGH |
| [PyPI: psycopg 3.3.4](https://pypi.org/project/psycopg/) | Successor to psycopg2 | HIGH |
| [PyPI: asyncpg 0.31.0](https://pypi.org/project/asyncpg/) | Async PG driver | HIGH |
| [PyPI: pydantic 2.13.4](https://pypi.org/project/pydantic/) | Production/stable | HIGH |
| [PyPI: pydantic-settings 2.14.2](https://pypi.org/project/pydantic-settings/) | Security patch release | HIGH |
| [Alembic 1.18.4 docs](https://alembic.sqlalchemy.org/) | Current docs version | HIGH |
| [Docker Hub: postgres:17-bookworm](https://hub.docker.com/_/postgres/tags?name=17) | PG 17.10 tags | HIGH |
| [Docker Hub: python:3.12-slim-bookworm](https://hub.docker.com/_/python/tags?name=3.12-slim-bookworm) | Base image | HIGH |
| [Docker Hub PG 18 PGDATA change](https://hub.docker.com/_/postgres) | Volume mount warning | HIGH |
| [uv 0.11.23 docs](https://docs.astral.sh/uv/getting-started/installation/) | Install/current version | HIGH |
| [PyPI: ruff 0.15.18](https://pypi.org/project/ruff/) | Dev tooling | HIGH |
| [Next.js 16 upgrade guide](https://nextjs.org/docs/app/guides/upgrading/version-16) | Current frontend generation | MEDIUM |
| [PyPI: uvicorn 0.49.0](https://pypi.org/project/uvicorn/) | ASGI server version | HIGH |
| [React RSC CVE advisory](https://react.dev/blog/2025/12/03/critical-security-vulnerability-in-react-server-components) | Minimum React/Next patch levels | HIGH |
| [shadcn Bento grid blocks](https://www.shadcn.io/blocks/hero-bento-grid) | Bento layout pattern | MEDIUM |

---
*Stack research for: SPCS Student Transcript System — Docker-based import, file linking, and future admin UI*
*Researched: 2026-06-21*
