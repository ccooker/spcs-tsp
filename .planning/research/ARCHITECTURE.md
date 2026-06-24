# Architecture Research

**Domain:** SPCS v2.0 — FastAPI REST + React SPA on existing Python CLI/SQLAlchemy backend
**Researched:** 2026-06-23
**Confidence:** HIGH (integration with shipped v1 codebase); MEDIUM (frontend build/deploy specifics)

## Standard Architecture

### System Overview (v2.0 target)

v2.0 adds a **thin HTTP presentation layer** and **React SPA** on top of the existing batch domain services. Business logic stays in `src/spcs/services/`; CLI and API are parallel entrypoints into the same code. PostgreSQL and the read-only `data/Student/` mount remain the persistence and file boundaries.

```
┌─────────────────────────────────────────────────────────────────────────────┐
│                         Presentation Layer (NEW)                             │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────────────────┐    ┌──────────────────────────────────┐  │
│  │  React SPA (Vite + Bento UI) │    │  Typer CLI (existing, retained)  │  │
│  │  static assets + client routes│    │  import · scan · report · workflow│  │
│  └──────────────┬───────────────┘    └─────────────────┬────────────────┘  │
│                 │ HTTP /api/*                           │ in-process       │
│                 ▼                                       ▼                   │
│  ┌──────────────────────────────────────────────────────────────────────┐  │
│  │              FastAPI app (NEW) — uvicorn on :8000                     │  │
│  │  GET  /api/students · GET /api/students/{sn} · POST /api/import|scan │  │
│  │  app.frontend("/", directory="web/dist") — SPA fallback (NEW)       │  │
│  └──────────────────────────────┬───────────────────────────────────────┘  │
├─────────────────────────────────┴───────────────────────────────────────────┤
│                    Domain Services (EXISTING — reuse, do not fork)           │
├─────────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────┐  ┌─────────────────┐  ┌─────────────────────────┐   │
│  │ StudentImport   │  │ DocumentScan    │  │ CompletenessService     │   │
│  │ Service         │  │ Service         │  │ (completeness_status)   │   │
│  └────────┬────────┘  └────────┬────────┘  └────────────┬────────────┘   │
│           │                    │                         │                  │
│  ┌────────┴────────────────────┴─────────────────────────┴──────────────┐   │
│  │  Shared: filename_matcher · mount_validator · audit · student_number│   │
│  └──────────────────────────────────────────────────────────────────────┘   │
├─────────────────────────────────────────────────────────────────────────────┤
│                    Data Access (EXISTING)                                    │
├─────────────────────────────────────────────────────────────────────────────┤
│  SQLAlchemy models · SessionLocal · Alembic · completeness_status VIEW      │
├─────────────────────────────────────────────────────────────────────────────┤
│  PostgreSQL (db)                    │  data/Student/ (ro bind mount)        │
└─────────────────────────────────────┴─────────────────────────────────────────┘
```

**Docker Compose (v1 → v2 delta):**

| Component | v1 (shipped) | v2 (target) | Change |
|-----------|--------------|-------------|--------|
| `db` | PostgreSQL 17 + healthcheck | unchanged | — |
| `app` | bootstrap → `tail -f /dev/null` | bootstrap → **uvicorn** | **MODIFIED** entrypoint |
| `app` ports | none | `8000:8000` | **NEW** HTTP exposure |
| `app` image | Python only | Python + **built React `dist/`** | **MODIFIED** multi-stage Dockerfile |
| Separate `web` service | — | not required | SPA served by FastAPI in same container |

For an internal single-school admin tool, **one `app` container serving API + static frontend** is sufficient. Skip nginx/Redis until scan latency or concurrent admins force it.

### Component Responsibilities

| Component | Responsibility | v1 / v2 | Implementation |
|-----------|----------------|---------|----------------|
| **bootstrap** | Migrations, mount validation, audit | existing | `spcs.bootstrap` — runs before uvicorn in entrypoint |
| **StudentImportService** | CSV → staging → upsert | existing | `services/student_import.py` — API calls `run(path)` |
| **DocumentScanService** | Walk DATA_ROOT, link files | existing | `services/document_scan.py` — API calls `run()` |
| **CompletenessService** | Read `completeness_status` view | existing | `services/completeness.py` — API maps dataclasses → JSON |
| **Typer CLI** | Rich tables, exit codes | existing | `cli.py` — keep; add ENH-01 workflow command |
| **FastAPI app** | HTTP routing, OpenAPI, static SPA | **NEW** | `src/spcs/api/` — thin handlers only |
| **API schemas** | Request/response DTOs | **NEW** | `src/spcs/schemas/api/` — Pydantic models for JSON |
| **React SPA** | Bento dashboard, matrix, filters | **NEW** | `web/` — Vite + React + TypeScript |
| **Session / DB** | Engine, SessionLocal | existing | `db/session.py` — optional `get_db()` dep for routes |
| **Settings** | DATABASE_URL, DATA_ROOT | existing | `config/settings.py` — add API_HOST/PORT if needed |

### New vs Modified Components

| Path / artifact | Status | Role in v2 |
|-----------------|--------|------------|
| `src/spcs/services/*` | **Reuse unchanged** (preferred) | Single source of truth for import, scan, completeness |
| `src/spcs/models/*` | **Reuse unchanged** | ORM + import_runs/scan_runs for operation status |
| `src/spcs/schemas/student_csv.py` | **Reuse** | CSV validation; API upload may reuse row schema |
| `src/spcs/cli.py` | **Modify** | Add `spcs workflow import-scan` (ENH-01); keep report commands |
| `src/spcs/bootstrap.py` | **Reuse unchanged** | Startup gate before HTTP |
| `src/spcs/db/session.py` | **Modify lightly** | Add `get_db()` generator for FastAPI Depends (optional refactor) |
| `src/spcs/api/main.py` | **NEW** | FastAPI factory, CORS, mount routes + frontend |
| `src/spcs/api/routes/students.py` | **NEW** | API-01, API-02 |
| `src/spcs/api/routes/operations.py` | **NEW** | API-03 import/scan triggers |
| `src/spcs/api/deps.py` | **NEW** | DB session, settings injection |
| `src/spcs/schemas/api/*.py` | **NEW** | JSON response shapes (StudentListItem, ChecklistResponse, …) |
| `web/` | **NEW** | React SPA source |
| `Dockerfile` | **Modify** | Node build stage → copy `web/dist` into runtime image |
| `scripts/entrypoint.sh` | **Modify** | `uvicorn spcs.api.main:app` instead of `tail -f /dev/null` |
| `docker-compose.yml` | **Modify** | Publish port 8000; optional upload volume for CSV |
| `pyproject.toml` | **Modify** | Add `fastapi`, `uvicorn[standard]`, `python-multipart` |
| `tests/integration/test_api_*.py` | **NEW** | httpx TestClient against live stack |

**Explicit non-goals (avoid duplication):**

- Do **not** copy SQL from `CompletenessService` into route handlers.
- Do **not** reimplement scan/import logic in API modules.
- Do **not** add a separate `repositories/` layer unless a service grows unwieldy — v1 services already encapsulate DB access.

## Recommended Project Structure

```
spcs-tsp/
├── docker-compose.yml              # MODIFIED: ports 8000:8000
├── Dockerfile                      # MODIFIED: frontend build stage
├── scripts/
│   └── entrypoint.sh               # MODIFIED: bootstrap + uvicorn
├── web/                            # NEW: React SPA
│   ├── package.json
│   ├── vite.config.ts              # proxy /api → localhost:8000 in dev
│   ├── src/
│   │   ├── api/                    # fetch wrappers for REST endpoints
│   │   ├── components/             # Bento cards, matrix, filters
│   │   ├── pages/                  # Dashboard, StudentDetail
│   │   └── App.tsx
│   └── dist/                       # build output (gitignored; COPY into image)
├── src/spcs/
│   ├── api/                        # NEW
│   │   ├── main.py                 # FastAPI app, frontend mount
│   │   ├── deps.py                 # get_db, get_settings
│   │   └── routes/
│   │       ├── students.py         # list, detail, matrix export
│   │       └── operations.py       # import, scan, workflow
│   ├── schemas/
│   │   ├── student_csv.py          # existing
│   │   └── api/                    # NEW response/request models
│   ├── services/                   # EXISTING — primary integration seam
│   │   ├── completeness.py
│   │   ├── document_scan.py
│   │   ├── student_import.py
│   │   └── ...
│   ├── cli.py                      # MODIFIED: workflow subcommand
│   ├── bootstrap.py
│   ├── config/settings.py
│   ├── db/session.py
│   └── models/
└── tests/
    ├── integration/
    │   ├── test_completeness_report.py   # existing
    │   └── test_api_students.py          # NEW
    └── unit/
```

### Structure Rationale

- **`services/` as the integration seam:** CLI already proves the pattern — instantiate service, call `run()` or `get_cohort()`, render result. API does the same but returns Pydantic/JSON instead of Rich tables.
- **`api/` stays thin:** Routes validate HTTP input, map exceptions to status codes, serialize dataclasses. No business rules in routes.
- **`schemas/api/` separate from `student_csv`:** CSV import schema is row-level validation; API responses are aggregated views (cohort rows, checklist). Prevents coupling upload format to dashboard JSON.
- **`web/` sibling to `src/`:** Standard monorepo layout; Vite builds to `web/dist`, Docker copies artifact into Python image. Dev uses Vite proxy; prod uses FastAPI `app.frontend()`.

## Architectural Patterns

### Pattern 1: Dual Entrypoint, Shared Domain (CLI + API)

**What:** Typer commands and FastAPI routes both call the same service classes in-process.
**When to use:** Always — core v2 integration principle.
**Trade-offs:** Sync services block the uvicorn worker during long import/scan; acceptable for admin-only batch ops at school scale. Defer Celery/Redis until scan exceeds ~2 minutes routinely.

**Example:**
```python
# src/spcs/api/routes/students.py
@router.get("/students", response_model=list[StudentListItem])
def list_students(
    class_name: str | None = None,
    year: str | None = None,
    service: CompletenessService = Depends(get_completeness_service),
):
    rows = service.get_cohort(class_name, year)
    return [StudentListItem.model_validate(row) for row in rows]
```

```python
# src/spcs/cli.py — unchanged pattern, different presentation
service = CompletenessService()
rows = service.get_cohort(class_name, year)
_render_cohort_report(rows)
```

### Pattern 2: Service Result → API DTO Mapping

**What:** Map existing dataclasses (`CohortRow`, `ChecklistRow`, `ImportResult`, `ScanResult`) to Pydantic response models via `model_validate` or explicit constructors.
**When to use:** Every read/write endpoint.
**Trade-offs:** Small mapping boilerplate vs. leaking internal dataclass shapes to OpenAPI. Prefer explicit API schemas for stable contracts.

**Example:**
```python
class ChecklistResponse(BaseModel):
    student_number: str
    full_name: str | None
    score: str
    documents: list[DocumentStatusItem]

    @classmethod
    def from_service(cls, header: StudentHeader, rows: list[ChecklistRow]) -> Self:
        return cls(
            student_number=header.student_number,
            full_name=header.full_name,
            score=header.score,
            documents=[DocumentStatusItem.model_validate(r) for r in rows],
        )
```

### Pattern 3: Sync Route Handlers for Sync Services

**What:** Define FastAPI routes with `def` (not `async def`) because `SessionLocal`, import, and scan are synchronous SQLAlchemy/psycopg.
**When to use:** v2 initial release — avoids async engine migration.
**Trade-offs:** One worker handles one long request at a time; use `--workers 1` or accept sequential admin ops. Migrate to `AsyncSession` + asyncpg only if concurrent API load demands it.

### Pattern 4: Operation Triggers via Existing Run Tables

**What:** POST `/api/import` and POST `/api/scan` invoke `StudentImportService.run()` and `DocumentScanService.run()`; return `ImportResult` / `ScanResult` fields plus `import_id` / `scan_run_id` from existing tables.
**When to use:** API-03; audit trail already exists in `import_runs`, `scan_runs`, `audit_log`.
**Trade-offs:** Long-running POST blocks until complete. Alternative: return 202 + poll `GET /api/operations/imports/{id}` — only add if UX requires it.

**Import file handling:** Accept `multipart/form-data` upload, write to temp path under `/tmp` or mounted `./data/templates`, pass `Path` to `service.run(path)`. Do not require admins to `docker compose exec` for CSV path.

### Pattern 5: FastAPI Serves React SPA (Single Container)

**What:** Multi-stage Docker build compiles `web/dist`; runtime registers API routes first, then `app.frontend("/", directory="web/dist", fallback="index.html")` for client-side routing.
**When to use:** Production Docker deployment per PROJECT.md.
**Trade-offs:** Couples frontend deploy to app image rebuild; simpler ops for internal tool vs. separate CDN/nginx.

**Example:**
```python
# src/spcs/api/main.py
app = FastAPI(title="SPCS Admin API")
app.include_router(students_router, prefix="/api")
app.include_router(operations_router, prefix="/api")

@app.get("/api/health")
def health():
    return {"status": "ok"}

# Register AFTER API routes so /api/* is never shadowed
app.frontend("/", directory="web/dist", fallback="index.html")
```

Official FastAPI `app.frontend()` checks API routes first and serves `index.html` fallback for SPA client routes ([FastAPI frontend docs](https://fastapi.tiangolo.com/tutorial/frontend/)).

### Pattern 6: ENH-01 Workflow Composition

**What:** New CLI command and optional API endpoint chain import then scan in one transactionally independent sequence (import commits, then scan).
**When to use:** ENH-01 — reduces admin steps; API can expose `POST /api/workflow/import-and-scan` calling both services sequentially.
**Implementation:** Small orchestrator in `services/workflow.py` or inline in CLI/API — not a third copy of import/scan logic.

## Data Flow

### v1 Flow (unchanged, still supported)

```
Admin → docker compose exec → spcs import students → spcs scan documents → spcs report roster
                                      │                        │
                                      ▼                        ▼
                                 students table          student_documents
                                      └──────────┬─────────┘
                                                 ▼
                                        completeness_status VIEW
```

### v2 Read Flow (API-01, API-02, UI-01–03)

```
Browser (React)
    │  GET /api/students?class=&year=
    ▼
FastAPI route (students.py)
    │  CompletenessService.get_cohort()
    ▼
SQL → completeness_status VIEW (+ students join in COHORT_SQL)
    ▼
JSON [CohortRow…] → StudentListItem[]
    ▼
React Bento grid / matrix renders score, status, missing_types

Browser → GET /api/students/{student_number}
    ▼
CompletenessService.get_checklist()
    ▼
JSON ChecklistResponse → student detail panel
```

**No filesystem access at read time** — same invariant as v1 CLI reports.

### v2 Write Flow (API-03, ENH-01)

```
Browser → POST /api/import (multipart CSV)
    ▼
Save upload → temp Path
    ▼
StudentImportService.run(path)  ──► students, import_runs, audit_log
    ▼
JSON ImportResult

Browser → POST /api/scan
    ▼
DocumentScanService.run()  ──► student_documents, scan_runs, scan_orphans, audit_log
    ▼
JSON ScanResult

Optional: POST /api/workflow/import-and-scan
    ▼
import.run() then scan.run() — same as ENH-01 CLI
```

### v2 Export Flow (UI-04)

```
Browser → GET /api/students/export.csv?class=&year=
    ▼
CompletenessService.get_cohort() → StreamingResponse text/csv
```

Implement export in API layer (serialize cohort rows) — do not add CSV logic to React beyond download trigger.

### State Management

| State | Location | Writers | Readers |
|-------|----------|---------|---------|
| Student roster | `students` | ImportService (CLI/API) | CompletenessService, API, UI |
| File links | `student_documents` | DocumentScanService | completeness_status view |
| Completeness | `completeness_status` VIEW | derived on read | CompletenessService, API, UI |
| Operation history | `import_runs`, `scan_runs`, `audit_log` | Services | API status endpoints (optional) |
| UI filter/search | React component state | — | Client-side over fetched cohort or server query params |

React should use **server state as source of truth** — fetch cohort after import/scan completes; no local mirroring of document link state.

## Suggested Build Order (v2.0)

Dependencies require **API before UI**, **shared services before both**.

| Phase | Deliverable | Depends on | New/Modified | Requirements |
|-------|-------------|------------|--------------|--------------|
| **1** | FastAPI skeleton + `/api/health` + deps | v1 shipped | NEW api/, MODIFY pyproject, entrypoint | infra |
| **2** | Read endpoints: student list + detail | Phase 1, CompletenessService | NEW routes/students.py, schemas/api | API-01, API-02 |
| **3** | Operation endpoints: import + scan | Phase 1, import/scan services | NEW routes/operations.py, multipart | API-03 |
| **4** | ENH-01 workflow (CLI + optional API) | Phase 3 | MODIFY cli.py, NEW workflow helper | ENH-01 |
| **5** | Docker HTTP: port, uvicorn, multi-stage frontend build | Phase 1 | MODIFY Dockerfile, compose, entrypoint | ops |
| **6** | React scaffold + API client + routing | Phase 2 (needs live API) | NEW web/ | UI foundation |
| **7** | Bento dashboard + completeness matrix | Phase 6 | NEW components | UI-01, UI-02 |
| **8** | Search/filter + CSV export | Phase 7 | NEW UI + export route | UI-03, UI-04 |
| **9** | Integration tests + README update | Phases 2–8 | NEW tests, MODIFY README | verification |

**Ordering rationale:**

1. **API read paths first** — validates JSON mapping against proven `CompletenessService` without UI noise; enables httpx contract tests.
2. **API write paths before UI** — dashboard buttons need working import/scan triggers.
3. **Docker HTTP before frontend polish** — confirms production-like single-container serve early.
4. **UI last** — Bento grid is a consumer; never reads PostgreSQL or filesystem directly.
5. **ENH-01 after individual import/scan API** — workflow composes proven operations.

**Parallelization:** Phase 5 (Docker) can start once Phase 1 health endpoint exists. Phase 6 (React scaffold) can begin in parallel with Phase 3 using mocked API or Phase 2 stubs.

## Integration Points

### External Boundaries

| Boundary | Pattern | Notes |
|----------|---------|-------|
| **Browser ↔ FastAPI** | HTTP JSON + static assets on `:8000` | Same origin in prod → no CORS needed; enable CORS for Vite dev (`localhost:5173`) |
| **FastAPI ↔ PostgreSQL** | Existing `DATABASE_URL` / SessionLocal | Same pool as CLI |
| **DocumentScanService ↔ filesystem** | Read-only `DATA_ROOT` mount | Unchanged; API never reads files for completeness |
| **CSV upload ↔ import** | Multipart → temp file → `Path` | Max size limit; validate extension `.csv` |

### Internal Boundaries (critical)

| From | To | Communication | Rule |
|------|-----|---------------|------|
| `api/routes/*` | `services/*` | Direct Python call | Routes ≤30 lines; delegate immediately |
| `cli.py` | `services/*` | Direct Python call | Unchanged |
| `api/routes/*` | `models/*` | **Avoid** — go through services | Prevents ORM leak into HTTP layer |
| `web/src/api/*` | `/api/*` | fetch/axios | UI never imports Python |
| Import | Scan | **No direct call** | Workflow orchestrator calls both; DB is handoff |
| Completeness | Scan/Import | **None** | Reads view only |

### API Endpoint Map (proposed)

| Method | Path | Service method | Requirement |
|--------|------|----------------|-------------|
| GET | `/api/health` | — | ops |
| GET | `/api/students` | `get_cohort(class, year)` | API-01 |
| GET | `/api/students/{sn}` | `get_checklist(sn)` | API-02 |
| GET | `/api/students/export.csv` | `get_cohort` → CSV stream | UI-04 |
| POST | `/api/import` | `StudentImportService.run(path)` | API-03 |
| POST | `/api/scan` | `DocumentScanService.run()` | API-03 |
| POST | `/api/workflow/import-and-scan` | workflow helper | ENH-01 |

Query params for API-01/UI-03: `class_name`, `year`, `status` (complete|incomplete), `q` (search student number/name — implement as SQL filter extension in service or post-filter for small cohorts).

### Exception Mapping

| Service exception | HTTP status |
|-------------------|-------------|
| `StudentNotFoundError` | 404 |
| `MountValidationError` | 503 (scan blocked) |
| `HeaderMismatchError` / validation | 422 |
| `SQLAlchemyError` | 500 |

## Scaling Considerations

| Scale | Architecture |
|-------|--------------|
| **Single school (~500–2k students)** | Monolith app container, sync services, single uvicorn worker — matches v2 target |
| **Larger cohort / slow scans** | Background task + poll `import_runs`/`scan_runs`; optional second worker |
| **Many concurrent admins** | Add uvicorn workers + connection pool tuning; still no Redis required |

**First bottleneck:** Full document scan duration on POST `/api/scan`. Mitigation: show scan progress in UI via run metadata; consider async job queue only if scans routinely exceed admin patience.

**Second bottleneck:** Cohort list payload size. Mitigation: pagination (`limit`/`offset`) on `GET /api/students` before UI ships if roster >500 rows.

## Anti-Patterns

### Anti-Pattern 1: Business Logic in FastAPI Routes

**What people do:** Copy `COHORT_SQL` or scan loops into route handlers.
**Why it's wrong:** CLI and API diverge; bugs fixed in one surface regress in the other.
**Do this instead:** Call `CompletenessService`, `StudentImportService`, `DocumentScanService` only.

### Anti-Pattern 2: React Fetching PostgreSQL or File Paths

**What people do:** Expose raw DB credentials to frontend or embed `DATA_ROOT` paths in UI.
**Why it's wrong:** Breaks boundary; leaks internal layout; CORS/security risk.
**Do this instead:** UI consumes `/api/*` only; paths in API responses are relative display strings from DB.

### Anti-Pattern 3: Separate Web Container Before Single-Container Works

**What people do:** nginx + app + web as three services for v2 day one.
**Why it's wrong:** Operational overhead for an internal tool with one admin user at a time.
**Do this instead:** FastAPI serves `web/dist`; split services only when static CDN or independent deploy cadence is required.

### Anti-Pattern 4: Async FastAPI with Sync SQLAlchemy Services

**What people do:** `async def` routes calling blocking `SessionLocal()` without thread pool.
**Why it's wrong:** Blocks event loop; false sense of concurrency.
**Do this instead:** Sync `def` routes for v2, or fully migrate to async SQLAlchemy in a dedicated phase.

### Anti-Pattern 5: Removing CLI When Web Ships

**What people do:** Replace CLI with UI-only ops.
**Why it's wrong:** CLI is proven for Docker exec debugging, CI, and automation; README workflow depends on it.
**Do this instead:** Keep CLI indefinitely; web is additive.

## Sources

- Shipped codebase: `src/spcs/cli.py`, `services/completeness.py`, `services/student_import.py`, `services/document_scan.py`, `bootstrap.py`, `docker-compose.yml` (HIGH confidence)
- `.planning/PROJECT.md` v2.0 requirements API-01–03, UI-01–04, ENH-01 (HIGH confidence)
- [FastAPI: Serve frontend with app.frontend()](https://fastapi.tiangolo.com/tutorial/frontend/) (HIGH confidence, official)
- `.planning/research/STACK.md` — FastAPI + React/Vite recommendations (MEDIUM confidence)
- `.planning/phases/04-completeness-operations/04-RESEARCH.md` — completeness_status view as API source (HIGH confidence, project)

---
*Architecture research for: SPCS Student Transcript System v2.0 Web Admin & API*
*Researched: 2026-06-23*
