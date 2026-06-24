# Phase 6: REST API - Research

**Researched:** 2026-06-23
**Domain:** FastAPI REST layer on existing sync SQLAlchemy services + Docker HTTP exposure
**Confidence:** HIGH

## Summary

Phase 6 adds a **thin FastAPI HTTP layer** on top of the shipped v1/v2 domain services (`CompletenessService`, `StudentImportService`, `DocumentScanService`, `ImportScanWorkflow`). No `src/spcs/api/` package exists yet; `pyproject.toml` has no FastAPI/uvicorn dependencies; `docker-compose.yml` publishes no HTTP port; `scripts/entrypoint.sh` runs bootstrap then `tail -f /dev/null`. Phase 5 delivered `ImportScanWorkflow` for ENH-01 — Phase 6 exposes the same orchestration via REST with **202 Accepted + poll** semantics (CONTEXT D-05–D-07), **mounted-path-only import** (D-01–D-04), and **scan mutex 409** (D-08).

The implementation is constrained to **services-only routes** (no ad-hoc SQL in `api/`), **sync `def` handlers** for DB-bound reads (D-13), and **`/api/v1` URL prefix** (D-14). Read endpoints map existing dataclasses (`CohortRow`, `ChecklistRow`) to Pydantic response models with CLI-parity shapes (D-09–D-12). Write endpoints must not block until import/scan completes — background execution with fresh `SessionLocal()` inside worker threads (services already manage their own sessions). A small service-layer extension is likely needed so POST handlers can return run IDs immediately while work continues asynchronously.

INFR-05 bundles Docker changes: expose port 8000, chain `bootstrap → uvicorn`, add Compose healthcheck on `/api/v1/health`. OpenAPI at `/docs` is FastAPI default. No React/`app.frontend()` this phase (Phase 7). No auth/RBAC (D-16, ENH-04 deferred).

**Primary recommendation:** Add `fastapi>=0.138.0` + `uvicorn[standard]>=0.49.0`; create `src/spcs/api/` with versioned routers calling existing services; extend import/scan services minimally for async run-ID handoff; use `threading.Thread` (not `BackgroundTasks`) for long operations; validate import paths under `/app/data/templates`; implement scan mutex via `scan_runs.status='running'` query.

<user_constraints>
## User Constraints (from CONTEXT.md)

### Locked Decisions

#### Import Input (API-03)
- **D-01:** **Mounted path only** — import trigger accepts a filesystem path on the mounted templates volume; no multipart upload (aligns with REQUIREMENTS.md out-of-scope: disk-native workflow, no in-app upload).
- **D-02:** **Templates directory only** — reject paths outside `/app/data/templates`; validate resolved path stays under that directory to prevent traversal.
- **D-03:** **Optional path with default** — omit `path` in request body → default to `/app/data/templates/students.csv`.
- **D-04:** **JSON request body** — `POST` with `Content-Type: application/json` and optional `{ "path": "..." }`.

#### Operation Response Timing (API-03)
- **D-05:** **Async + poll** — `POST` import/scan/workflow endpoints return **202 Accepted** with run ID(s) immediately; client polls status until complete. Do not block HTTP until import/scan finishes.
- **D-06:** **Separate run status endpoints** — `GET /import-runs/{id}` and `GET /scan-runs/{id}` poll existing `import_runs` / `scan_runs` tables (mirrors CLI run IDs).
- **D-07:** **Combined workflow: two run IDs** — `POST /workflow/import-and-scan` returns both `import_run_id` and `scan_run_id` in the 202 response; poll each separately (consistent with Phase 5 D-10, no workflow-level run ID).
- **D-08:** **Scan mutex — 409 on concurrent scan** — if a scan is already in progress (CLI or API), second `POST /scan` (or scan leg of workflow) returns **409 Conflict**; import may proceed independently unless planner adds import mutex.

#### Read Endpoints (API-01, API-02) — Inherited from Prior Phases
- **D-09:** **Services-only routes** — FastAPI handlers call `CompletenessService`, `StudentImportService`, `DocumentScanService`, and `ImportScanWorkflow`; no ad-hoc SQL in `src/spcs/api/`.
- **D-10:** **Roster shape matches CLI** — score as `4/6`, status `Complete`/`Incomplete`, `missing_types` as comma-separated display names, sort lowest-score-first (Phase 4 D-06–D-12).
- **D-11:** **Checklist shape matches CLI** — six rows per student, `Present`/`Missing` status, path column shows `relative_path` or `MISSING` (Phase 4 D-14–D-16).
- **D-12:** **Class/year query filters** — `GET /students?class=&year=` maps to existing `CompletenessService.get_cohort()` filters.

#### Infrastructure (INFR-05)
- **D-13:** **Sync route handlers** — use `def` (not `async def`) for DB-bound endpoints; existing sync SQLAlchemy + service layer.
- **D-14:** **URL prefix `/api/v1`** — versioned API paths per STACK.md research (`/api/v1/students`, `/api/v1/import`, etc.).
- **D-15:** **Health + OpenAPI** — `GET /api/health` (or `/api/v1/health`) for Docker healthcheck; OpenAPI UI at `/docs` (ROADMAP success criterion 5).
- **D-16:** **No auth in v2.0** — internal staff tool on trusted network; RBAC deferred (ENH-04). No API-key gate unless planner adds network-layer note in Docker docs.

### Claude's Discretion
- Exact endpoint paths and router module layout (`students.py`, `operations.py`, `runs.py`).
- Roster pagination defaults (`limit`/`offset`, default page size) — ROADMAP requires paginated roster; planner sets sensible defaults for ~500–1000 students.
- Whether scan-only `POST /scan` body is empty `{}` or no body.
- Background execution mechanism (`BackgroundTasks`, `run_in_threadpool`, or dedicated worker thread) for async import/scan.
- How scan mutex is implemented (DB flag, in-process lock, or `scan_runs` status check).
- Pydantic response schema field naming (camelCase vs snake_case for JSON).
- Docker Compose port mapping, uvicorn command, entrypoint changes (keep CLI exec working alongside HTTP).
- Whether failed import on workflow returns `scan_run_id: null` and `scan_skipped: true` in 202 body.
- Integration tests: API vs CLI parity on fixture DB, 409 concurrent scan, path traversal rejection.

### Deferred Ideas (OUT OF SCOPE)
- **Endpoint layout & roster pagination** — not discussed; planner discretion per Claude's Discretion (research suggests separate operation routes and offset pagination).
- **Multipart CSV upload** — user chose mounted path only; browser upload deferred post-v2 if needed.
- **Unified `/jobs/{id}` abstraction** — user chose separate import-runs/scan-runs endpoints.
- **RBAC / API keys (ENH-04)** — deferred; trusted network only in v2.0.
- **React SPA / Bento UI (Phases 7–8)** — API is transport layer only this phase.
</user_constraints>

<phase_requirements>
## Phase Requirements

| ID | Description | Research Support |
|----|-------------|------------------|
| INFR-05 | Docker Compose serves FastAPI on configured HTTP port with health check | uvicorn entrypoint after bootstrap; `ports: "${APP_PORT:-8000}:8000"`; Compose `healthcheck` on `/api/v1/health`; `fastapi` + `uvicorn[standard]` in pyproject.toml |
| API-01 | Paginated student roster with completeness status via REST | `CompletenessService.get_cohort()` + route-layer offset/limit slice; Pydantic models mirroring `CohortRow`; query params `class`, `year` |
| API-02 | Per-student document checklist (six types, present/missing, paths) via REST | `CompletenessService.get_checklist()` → 404 on `StudentNotFoundError`; six-row checklist response matching CLI |
| API-03 | Trigger CSV import and document scan via REST | Mounted-path JSON POST; `ImportScanWorkflow` for combo; 202 + run IDs; poll `import_runs`/`scan_runs`; scan mutex 409; background thread execution |
</phase_requirements>

## Architectural Responsibility Map

| Capability | Primary Tier | Secondary Tier | Rationale |
|------------|-------------|----------------|-----------|
| HTTP routing & OpenAPI | API / Backend (FastAPI) | — | New presentation layer; no business rules |
| Completeness reads (roster, detail) | API / Backend | Database (via services) | Routes delegate to `CompletenessService`; view SQL stays in service |
| Import/scan/workflow triggers | API / Backend | Database + filesystem (via services) | Routes validate path, check mutex, spawn background work; services own I/O |
| Run status polling | API / Backend | Database | Routes read `import_runs`/`scan_runs` ORM rows; no new job abstraction |
| Path traversal validation | API / Backend | — | HTTP input boundary before calling import service |
| Scan concurrency control | API / Backend (+ service) | Database | Mutex check queries `scan_runs.status='running'` before starting scan |
| Docker HTTP exposure | Infrastructure (Compose + entrypoint) | API / Backend | INFR-05: port publish, healthcheck, uvicorn process |
| OpenAPI docs at `/docs` | API / Backend (FastAPI built-in) | — | Auto-generated from Pydantic schemas |
| CLI coexistence | Infrastructure (same container) | API / Backend | `docker compose exec` runs Typer while uvicorn serves HTTP |

## Standard Stack

### Core

| Library | Version | Purpose | Why Standard |
|---------|---------|---------|--------------|
| **FastAPI** | 0.138.0 | REST API, OpenAPI, Pydantic v2 integration | Shares Pydantic 2.13.4 already in project; auto `/docs`; sync route support [CITED: fastapi.tiangolo.com] |
| **uvicorn[standard]** | 0.49.0 | ASGI server in Docker | Official FastAPI deployment server; httptools + uvloop via `[standard]` [CITED: pypi.org/project/uvicorn] |
| **Pydantic** | 2.13.4 (existing) | Request/response schemas | Already in pyproject.toml; reuse field names from service dataclasses |
| **SQLAlchemy** | 2.0.51 (existing) | ORM for run-status reads | Sync `SessionLocal`; services manage sessions today |

### Supporting

| Library | Version | Purpose | When to Use |
|---------|---------|---------|-------------|
| **httpx** | 0.28.1 | API integration tests | `TestClient` built on Starlette/HTTPX; dev dependency [CITED: fastapi.tiangolo.com/tutorial/testing] |
| **pytest** | 8.3+ (existing) | Test runner | Unit + integration tests with `@pytest.mark.integration` |

### Alternatives Considered

| Instead of | Could Use | Tradeoff |
|------------|-----------|----------|
| Sync `def` routes + existing sync services | asyncpg + AsyncSession | Forces full service rewrite; defer per STACK.md |
| `threading.Thread` for long ops | FastAPI `BackgroundTasks` | BackgroundTasks shares process, session lifecycle risks on long import/scan [CITED: PITFALLS.md #3] |
| Mounted path JSON body | multipart upload | Locked out by D-01; ARCHITECTURE.md multipart pattern superseded by CONTEXT |
| Celery + Redis | in-process thread pool | Overkill for single-school admin concurrency |

**Installation:**

```bash
uv add "fastapi>=0.138.0" "uvicorn[standard]>=0.49.0"
uv add --dev "httpx>=0.28"
```

**Version verification:** `pip index versions fastapi` → 0.138.0 (2026-06-20); `uvicorn` → 0.49.0; `httpx` → 0.28.1 [VERIFIED: PyPI registry via pip index]

## Package Legitimacy Audit

| Package | Registry | Age | Downloads | Source Repo | Verdict | Disposition |
|---------|----------|-----|-----------|-------------|---------|-------------|
| fastapi | PyPI | 2026-06-20 (0.138.0) | unknown to seam | github.com/fastapi/fastapi | SUS | Flagged — seam `too-new`; proceed — official FastAPI project, STACK.md locked |
| uvicorn | PyPI | 2026-06-03 (0.49.0) | unknown to seam | github.com/Kludex/uvicorn | SUS | Flagged — seam `too-new`; proceed — official ASGI server |
| httpx | PyPI | 2024-12-06 (0.28.1) | unknown to seam | github.com/encode/httpx | SUS | Flagged — seam `unknown-downloads`; proceed — Starlette/FastAPI test stack |

**Packages removed due to [SLOP] verdict:** none

**Packages flagged as suspicious [SUS]:** fastapi, uvicorn, httpx — planner may add `checkpoint:human-verify` before first install; packages are authoritative stack choices from `.planning/research/STACK.md` and verified on PyPI. No postinstall scripts detected.

## Architecture Patterns

### System Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Admin Client (curl / Phase 7 UI)                 │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ HTTP
                                ▼
┌─────────────────────────────────────────────────────────────────────────┐
│  Docker app container                                                    │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │ bootstrap → uvicorn :8000                                        │   │
│  │  FastAPI /api/v1/*  +  /docs (OpenAPI)                           │   │
│  └────────────┬───────────────────────────────┬─────────────────────┘   │
│               │ sync def routes              │ POST 202 + thread       │
│               ▼                              ▼                         │
│  ┌────────────────────────┐    ┌──────────────────────────────────┐   │
│  │ CompletenessService    │    │ StudentImportService             │   │
│  │ get_cohort / checklist │    │ DocumentScanService              │   │
│  └───────────┬────────────┘    │ ImportScanWorkflow               │   │
│              │                 └──────────────┬───────────────────┘   │
│              │                                │                        │
│              ▼                                ▼                        │
│  ┌──────────────────────────────────────────────────────────────────┐   │
│  │ PostgreSQL: students, student_documents, completeness_status,   │   │
│  │ import_runs, scan_runs, audit_log                                │   │
│  └──────────────────────────────────────────────────────────────────┘   │
│              ▲                                ▲                        │
│              │ read-only mount               │ templates CSV path      │
│  ┌───────────┴────────────┐    ┌─────────────┴──────────────────────┐ │
│  │ /data/Student (ro)     │    │ /app/data/templates (ro)           │ │
│  └────────────────────────┘    └────────────────────────────────────┘ │
│  Parallel: docker compose exec → Typer CLI (same services)              │
└─────────────────────────────────────────────────────────────────────────┘
```

### Recommended Project Structure

```
src/spcs/
├── api/
│   ├── main.py              # FastAPI app, include routers, /docs
│   ├── deps.py              # get_db (run polling), settings, templates root constant
│   ├── exceptions.py        # Map service errors → HTTP status (optional)
│   └── routes/
│       ├── health.py        # GET /api/v1/health
│       ├── students.py      # API-01, API-02
│       ├── operations.py    # API-03 POST import/scan/workflow
│       └── runs.py          # GET import-runs/{id}, scan-runs/{id}
├── schemas/
│   └── api/                 # Pydantic request/response DTOs
│       ├── students.py
│       ├── operations.py
│       └── runs.py
├── services/                # EXISTING — extend minimally for async run handoff
│   ├── completeness.py
│   ├── student_import.py
│   ├── document_scan.py
│   └── import_scan_workflow.py
└── db/session.py            # Add get_db() generator for run-status routes
```

### Pattern 1: Thin Sync Routes → Services (API-01, API-02)

**What:** `def` route handlers instantiate or inject services and return Pydantic models mapped from dataclasses.
**When to use:** All read endpoints per D-13.
**Example:**

```python
# Source: codebase pattern + FastAPI sync route behavior [CITED: github.com/fastapi/fastapi#2619]
from fastapi import APIRouter, HTTPException, Query

from spcs.services.completeness import CompletenessService, StudentNotFoundError
from spcs.schemas.api.students import StudentListResponse, StudentDetailResponse

router = APIRouter(prefix="/students", tags=["students"])

@router.get("", response_model=StudentListResponse)
def list_students(
    class_name: str | None = Query(None, alias="class"),
    year: str | None = None,
    limit: int = Query(50, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    rows = CompletenessService().get_cohort(class_name, year)
    page = rows[offset : offset + limit]
    return StudentListResponse(
        items=[StudentListItem.from_cohort_row(r) for r in page],
        total=len(rows),
        limit=limit,
        offset=offset,
    )

@router.get("/{student_number}", response_model=StudentDetailResponse)
def get_student(student_number: str):
    try:
        header, checklist = CompletenessService().get_checklist(student_number)
    except StudentNotFoundError:
        raise HTTPException(status_code=404, detail="Student not found")
    return StudentDetailResponse.from_service(header, checklist)
```

### Pattern 2: 202 Accepted + Background Thread + Poll (API-03)

**What:** POST returns immediately with run ID(s); worker thread calls existing `service.run()` with its own `SessionLocal()` (services already create sessions internally).
**When to use:** Import, scan, workflow triggers per D-05.
**Why not BackgroundTasks alone:** Long jobs need fresh DB sessions and survive response teardown concerns [CITED: PITFALLS.md #3; fastapi.tiangolo.com/tutorial/background-tasks].

**Run ID handoff:** `StudentImportService.run()` and `DocumentScanService.run()` create `import_runs`/`scan_runs` rows at the start of `_run()` (status=`running`) before heavy work. To return run ID in 202 **before** work finishes, planner should either:
1. **Recommended:** Extract `begin_import_run(path) -> int` / `begin_scan_run() -> int` in services (shared with existing `run()`), then background thread calls `execute_* (run_id, ...)`.
2. **Alternative:** Route inserts run row via small helper in `services/operations_runner.py` that delegates to existing `_run` internals — higher duplication risk.

**Example (scan trigger skeleton):**

```python
# Source: CONTEXT D-05/D-08 + codebase scan_runs model
import threading
from fastapi import APIRouter, HTTPException, status
from sqlalchemy import select

from spcs.db.session import SessionLocal
from spcs.models.scan_runs import ScanRun
from spcs.services.document_scan import DocumentScanService

router = APIRouter(prefix="/scan", tags=["operations"])

def _scan_running() -> bool:
    session = SessionLocal()
    try:
        return session.scalar(
            select(ScanRun.id).where(ScanRun.status == "running").limit(1)
        ) is not None
    finally:
        session.close()

@router.post("", status_code=status.HTTP_202_ACCEPTED)
def trigger_scan():
    if _scan_running():
        raise HTTPException(status_code=409, detail="Scan already in progress")
    # After service refactor: run_id = DocumentScanService().begin_scan_run()
    # threading.Thread(target=DocumentScanService().execute_scan, args=(run_id,), daemon=True).start()
    # return {"scan_run_id": run_id, "status": "running"}
    ...
```

### Pattern 3: Mounted Path Validation (D-01–D-04)

**What:** Resolve user path under fixed templates root; reject traversal.
**When to use:** `POST /api/v1/import` and workflow import leg.

```python
# Source: CONTEXT D-02/D-03; Python 3.12 Path.is_relative_to
from pathlib import Path

TEMPLATES_ROOT = Path("/app/data/templates")

def resolve_import_path(path: str | None) -> Path:
    candidate = TEMPLATES_ROOT / (path or "students.csv")
    resolved = candidate.resolve()
    if not resolved.is_relative_to(TEMPLATES_ROOT.resolve()):
        raise HTTPException(status_code=400, detail="Path must stay under templates directory")
    if not resolved.is_file():
        raise HTTPException(status_code=404, detail="CSV file not found")
    return resolved
```

### Pattern 4: Run Status Polling (D-06)

**What:** `GET /api/v1/import-runs/{id}` and `GET /api/v1/scan-runs/{id}` serialize ORM rows.
**When to use:** Client poll after 202.

```python
# Source: src/spcs/models/import_runs.py, scan_runs.py
@router.get("/import-runs/{run_id}")
def get_import_run(run_id: int, db: Session = Depends(get_db)):
    run = db.get(ImportRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Import run not found")
    return ImportRunResponse.model_validate(run)
```

### Pattern 5: Docker HTTP (INFR-05)

**What:** Entrypoint runs bootstrap then uvicorn; Compose publishes port and healthchecks API.

```yaml
# docker-compose.yml delta
app:
  ports:
    - "${APP_PORT:-8000}:8000"
  healthcheck:
    test: ["CMD-SHELL", "curl -f http://localhost:8000/api/v1/health || exit 1"]
    interval: 10s
    timeout: 5s
    retries: 5
    start_period: 30s
```

```bash
# scripts/entrypoint.sh delta
uv run python -m spcs.bootstrap || exit 1
exec uv run uvicorn spcs.api.main:app --host 0.0.0.0 --port 8000
```

```python
# src/spcs/api/main.py
from fastapi import FastAPI
from spcs.api.routes import health, students, operations, runs

app = FastAPI(title="SPCS Transcript API", version="2.0.0")
app.include_router(health.router, prefix="/api/v1")
app.include_router(students.router, prefix="/api/v1")
app.include_router(operations.router, prefix="/api/v1")
app.include_router(runs.router, prefix="/api/v1")
# No app.frontend() in Phase 6 — Phase 7 adds SPA
```

### Anti-Patterns to Avoid

- **Business logic in routes:** Copying `COHORT_SQL` or scan loops into `api/` — use services only (PITFALLS #1).
- **`async def` + sync SQLAlchemy unwrapped:** Blocks event loop or causes subtle pool issues [CITED: github.com/fastapi/fastapi#3205].
- **Blocking POST until scan completes:** Proxy timeouts and duplicate scan clicks (PITFALLS #2).
- **Multipart CSV upload:** Contradicts locked D-01 despite older ARCHITECTURE.md sketch.
- **Replacing entrypoint without bootstrap:** Skips migrations/mount validation (PITFALLS #5).
- **CORS `*` in production:** Unnecessary for same-origin Phase 7; defer dev-only CORS to Phase 7 Vite proxy.

## Don't Hand-Roll

| Problem | Don't Build | Use Instead | Why |
|---------|-------------|-------------|-----|
| OpenAPI schema generation | Manual Swagger YAML | FastAPI auto `/docs` | Built-in, stays in sync with Pydantic models |
| HTTP server | Custom WSGI/ASGI wrapper | uvicorn | Standard FastAPI deployment |
| JSON schema validation | Manual dict checks | Pydantic v2 models | Already project standard |
| Job persistence | New jobs table | `import_runs` / `scan_runs` | Audit trail exists; D-06 locked |
| Completeness queries | Duplicate SQL in routes | `CompletenessService` | CLI/API parity |
| Path safety | String prefix checks only | `Path.resolve()` + `is_relative_to()` | Traversal-resistant |
| Async job queue | Celery/Redis | Thread pool + existing run tables | School-scale concurrency |

**Key insight:** The domain is already implemented in `services/`; Phase 6 is serialization + HTTP semantics + Docker wiring, not new business rules.

## Common Pitfalls

### Pitfall 1: No Run ID in 202 Response

**What goes wrong:** Background thread creates run ID inside `service.run()` but POST returns before thread starts — client cannot poll.
**Why it happens:** Existing `run()` API is synchronous end-to-end.
**How to avoid:** Extract run creation to synchronous prelude (`begin_*_run`) shared by CLI and API paths.
**Warning signs:** Integration tests cannot poll immediately after POST.

### Pitfall 2: Scan Mutex Only in API Layer

**What goes wrong:** CLI scan + API scan still overlap — two `scan_runs` with `status='running'`.
**Why it happens:** Mutex check only in route, not service.
**How to avoid:** Check `scan_runs.status='running'` in route **and** at start of `DocumentScanService._run()` (shared guard); API returns 409, CLI exits 1 with message.
**Warning signs:** Parallel integration tests show duplicate running scan rows.

### Pitfall 3: Session Closed in Background Work

**What goes wrong:** Passing request-scoped session to background task → `Session is closed`.
**Why it happens:** BackgroundTasks after response; or shared session across threads.
**How to avoid:** Background worker calls services that open their own `SessionLocal()` (current pattern).
**Warning signs:** Intermittent failures after 202 response.

### Pitfall 4: Pagination Changes Sort Order

**What goes wrong:** DB-level LIMIT without full cohort sort breaks "lowest score first" default.
**Why it happens:** Adding SQL pagination before Phase 4 sort contract validated.
**How to avoid:** Call `get_cohort()` (already sorted), slice in Python for v2 cohort sizes (~500–1000).
**Warning signs:** Page 2 students appear more complete than page 1.

### Pitfall 5: Healthcheck Before Bootstrap Completes

**What goes wrong:** Compose marks app healthy while migrations still running.
**Why it happens:** Healthcheck interval too aggressive vs bootstrap duration.
**How to avoid:** `start_period: 30s` on healthcheck; health endpoint returns 200 only when app ready (simple `{"status":"ok"}` suffices).
**Warning signs:** First API calls fail with schema errors after `up`.

### Pitfall 6: ARCHITECTURE.md Multipart Assumption

**What goes wrong:** Planner implements file upload contradicting user decision.
**Why it happens:** Stale research doc Pattern 4 mentions multipart.
**How to avoid:** Honor CONTEXT D-01 — JSON path on mounted volume only.
**Warning signs:** `python-multipart` added to dependencies.

## Code Examples

### get_db() for Run Polling Routes

```python
# Source: FastAPI SQLAlchemy yield pattern [CITED: fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield]
from collections.abc import Generator
from sqlalchemy.orm import Session
from spcs.db.session import SessionLocal

def get_db() -> Generator[Session, None, None]:
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
```

Note: `CompletenessService` opens its own sessions today — `get_db()` is for run-status routes and future refactors, not required for read routes that call services directly.

### FastAPI TestClient Smoke Test

```python
# Source: [CITED: fastapi.tiangolo.com/tutorial/testing]
from fastapi.testclient import TestClient
from spcs.api.main import app

client = TestClient(app)

def test_health():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"
```

### Exception Mapping

| Service exception | HTTP status |
|-------------------|-------------|
| `StudentNotFoundError` | 404 |
| Path outside templates / not found | 400 / 404 |
| Scan already running | 409 |
| `MountValidationError` (scan) | 503 |
| `HeaderMismatchError` / Pydantic validation | 422 |
| Import/scan run not found | 404 |

## State of the Art

| Old Approach | Current Approach | When Changed | Impact |
|--------------|------------------|--------------|--------|
| CLI-only admin (`tail -f /dev/null` container) | uvicorn serves `/api/v1/*` | Phase 6 (INFR-05) | HTTP port + healthcheck |
| Sync blocking POST for batch ops | 202 + poll via run tables | CONTEXT D-05 (2026-06-23) | Avoids proxy timeout |
| Multipart CSV upload (research sketch) | Mounted path JSON body | CONTEXT D-01 (2026-06-23) | Disk-native workflow preserved |
| Unified `/jobs/{id}` | Separate import-runs/scan-runs | CONTEXT D-06 | Matches CLI run IDs |

**Deprecated/outdated:**
- ARCHITECTURE.md Pattern 4 multipart import — superseded by Phase 6 CONTEXT.
- PITFALLS #13 "upload-only" — superseded by mounted-path validation (still requires path safety).

## Assumptions Log

| # | Claim | Section | Risk if Wrong |
|---|-------|---------|---------------|
| A1 | Default pagination `limit=50`, `max=200` suits ~500–1000 students | Patterns | UI needs different page size |
| A2 | `curl` available in slim Docker image for healthcheck | INFR-05 | Healthcheck fails — use `wget` or Python probe |
| A3 | Service split for `begin_*_run` / `execute_*` is acceptable minimal refactor | Pattern 2 | 202 cannot return run ID without larger service rewrite |
| A4 | Scan mutex via `scan_runs.status='running'` query is sufficient (no import mutex) | Pattern 2 | Concurrent imports may overlap per D-08 allowance |

## Open Questions (RESOLVED)

1. **Background execution mechanism**
   - What we know: D-05 requires 202; PITFALLS warns against BackgroundTasks for long jobs; D-13 prefers sync routes.
   - Recommendation: **`threading.Thread(daemon=True)`** calling service methods; keep POST handler as sync `def`.
   - **RESOLVED:** Plans 06-02/06-04 use `threading.Thread(daemon=True)` for import, scan, and workflow execute paths; POST handlers remain sync `def` per D-13.

2. **Workflow 202 body on import failure**
   - What we know: Phase 5 skips scan on import failure; D-07 wants two run IDs when both start.
   - Recommendation: Return `import_run_id`, `scan_run_id: null`, `scan_skipped: true` when import fails in background (matches Phase 5 semantics).
   - **RESOLVED:** Plan 06-04 returns both run IDs at 202 when mutex succeeds; `execute_workflow` marks scan skipped/cancelled on import failure per Phase 5 D-05; response schema documents pre-allocated IDs.

3. **Health path: `/api/v1/health` vs `/api/health`**
   - What we know: D-14 locks `/api/v1` prefix; D-15 mentions both.
   - Recommendation: **`GET /api/v1/health`** as canonical; document in Compose healthcheck.
   - **RESOLVED:** Plan 06-01 implements `GET /api/v1/health`; Compose healthcheck targets that path per INFR-05.

4. **JSON field naming**
   - What we know: Discretion allows camelCase vs snake_case.
   - Recommendation: **`snake_case`** — matches Python dataclasses, OpenAPI defaults, Phase 7 fetch with minimal mapping.
   - **RESOLVED:** Plan 06-03 Pydantic schemas use snake_case field names (`student_number`, `class_name`, etc.) for OpenAPI and Phase 7 fetch.

5. **Scan mutex in CLI**
   - What we know: D-08 says concurrent scan from CLI or API returns 409/exit 1.
   - Recommendation: Add shared guard in `DocumentScanService._run()` so CLI and API both enforce mutex.
   - **RESOLVED:** Plan 06-02 enforces mutex in `DocumentScanService.begin_scan_run` and `execute_scan` (service-layer query on `scan_runs.status='running'`); CLI maps `ScanAlreadyRunningError` to exit 1; API routes return 409. Plan 06-02 `begin_workflow` acquires scan slot before import run to avoid orphan `import_runs` on mutex failure.

## Environment Availability

| Dependency | Required By | Available | Version | Fallback |
|------------|------------|-----------|---------|----------|
| Python 3.12 | Project runtime | ✓ (Dockerfile) | 3.12-slim-bookworm | — |
| uv | Docker build/sync | ✓ (Docker image) | latest astral | pip install in dev only |
| Docker Compose | INFR-05 integration tests | ✓ (project standard) | — | — |
| fastapi | Phase 6 | ✗ (not in pyproject yet) | 0.138.0 target | install in plan |
| uvicorn | Phase 6 | ✗ | 0.49.0 target | install in plan |
| PostgreSQL 17 | All API data | ✓ (compose db service) | 17-bookworm | — |
| curl (healthcheck) | Compose healthcheck | ✗ (slim image) | — | Add curl to Dockerfile or use Python HTTP probe |

**Missing dependencies with no fallback:**
- fastapi, uvicorn — must add to pyproject.toml before implementation

**Missing dependencies with fallback:**
- curl in healthcheck — use `python -c "urllib.request.urlopen(...)"` probe instead

## Validation Architecture

### Test Framework

| Property | Value |
|----------|-------|
| Framework | pytest 8.3+ (existing) |
| Config file | `pyproject.toml` `[tool.pytest.ini_options]` |
| Quick run command | `uv run pytest tests/unit/test_api_*.py -x` |
| Full suite command | `uv run pytest tests/ -x` |
| API client | `fastapi.testclient.TestClient` [CITED: fastapi.tiangolo.com/tutorial/testing] |

### Phase Requirements → Test Map

| Req ID | Behavior | Test Type | Automated Command | File Exists? |
|--------|----------|-----------|-------------------|-------------|
| INFR-05 | Health endpoint 200 on configured port | integration | `DATABASE_URL=... pytest tests/integration/test_api_health.py -x` | ❌ Wave 0 |
| API-01 | Paginated roster matches CLI shape/sort | integration | `pytest tests/integration/test_api_students.py::test_roster_pagination -x` | ❌ Wave 0 |
| API-02 | Six-row checklist, Present/Missing, paths | integration | `pytest tests/integration/test_api_students.py::test_student_detail -x` | ❌ Wave 0 |
| API-03 | POST import/scan 202 + poll completes | integration | `pytest tests/integration/test_api_operations.py -x` | ❌ Wave 0 |
| API-03 | Path traversal rejected | unit | `pytest tests/unit/test_api_path_validation.py -x` | ❌ Wave 0 |
| API-03 | Concurrent scan → 409 | integration | `pytest tests/integration/test_api_operations.py::test_scan_mutex -x` | ❌ Wave 0 |
| D-09 | API vs CLI roster parity | integration | `pytest tests/integration/test_api_cli_parity.py -x` | ❌ Wave 0 |

### Sampling Rate

- **Per task commit:** `uv run pytest tests/unit/test_api_*.py -x`
- **Per wave merge:** `uv run pytest tests/integration/test_api_*.py -x` (requires `DATABASE_URL`)
- **Phase gate:** Full suite green before `/gsd-verify-work`

### Wave 0 Gaps

- [ ] `src/spcs/api/main.py` — FastAPI app factory
- [ ] `src/spcs/api/deps.py` — `get_db()`
- [ ] `src/spcs/schemas/api/` — response models
- [ ] `tests/unit/test_api_path_validation.py` — traversal rejection
- [ ] `tests/integration/test_api_health.py` — INFR-05
- [ ] `tests/integration/test_api_students.py` — API-01, API-02
- [ ] `tests/integration/test_api_operations.py` — API-03, mutex, 202 poll
- [ ] `pyproject.toml` — add fastapi, uvicorn, httpx dev
- [ ] `docker-compose.yml` + `scripts/entrypoint.sh` — HTTP port, healthcheck

## Security Domain

### Applicable ASVS Categories

| ASVS Category | Applies | Standard Control |
|---------------|---------|------------------|
| V2 Authentication | no (v2.0) | Deferred ENH-04; D-16 no auth — document trusted-network assumption |
| V3 Session Management | no | N/A |
| V4 Access Control | partial | No RBAC; path validation restricts import to templates mount |
| V5 Input Validation | yes | Pydantic request models; `resolve_import_path()`; student number via existing normalizer |
| V6 Cryptography | no | No secrets in API layer this phase |

### Known Threat Patterns for FastAPI + mounted paths

| Pattern | STRIDE | Standard Mitigation |
|---------|--------|---------------------|
| Path traversal on import `path` | Tampering | `Path.resolve()` + `is_relative_to(TEMPLATES_ROOT)`; reject `..` |
| Unauthenticated roster exposure | Information disclosure | Trusted network per D-16; document LAN-only deployment; plan ENH-04 |
| Concurrent scan race | Denial of service / data integrity | 409 mutex on `scan_runs.status='running'` |
| Error stack traces to client | Information disclosure | Map exceptions to stable HTTP errors; log details server-side |
| OpenAPI `/docs` on LAN | Information disclosure | Accept for v2 internal tool; optional prod disable in Phase 8 |

## Project Constraints (from .cursor/rules/)

No `.cursor/rules/` or `.claude/.cursor/rules/` files found in repository — no additional project-specific rule directives beyond user rules and GSD config (`security_enforcement: true`, `nyquist_validation: true`).

## Sources

### Primary (HIGH confidence)

- `src/spcs/services/completeness.py`, `student_import.py`, `document_scan.py`, `import_scan_workflow.py` — service contracts and dataclasses
- `src/spcs/models/import_runs.py`, `scan_runs.py` — poll targets
- `.planning/phases/06-rest-api/06-CONTEXT.md` — locked decisions (authoritative for Phase 6)
- `.planning/research/STACK.md`, `PITFALLS.md` — FastAPI/sync/thread patterns
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/) — TestClient
- [FastAPI Background Tasks](https://fastapi.tiangolo.com/tutorial/background-tasks/) — 202 pattern, caveats
- [FastAPI Dependencies with yield](https://fastapi.tiangolo.com/tutorial/dependencies/dependencies-with-yield/) — get_db pattern
- PyPI via `pip index versions` — fastapi 0.138.0, uvicorn 0.49.0, httpx 0.28.1

### Secondary (MEDIUM confidence)

- `.planning/research/ARCHITECTURE.md` — layered monolith (note: multipart import superseded by CONTEXT)
- [FastAPI sync route thread pool behavior](https://github.com/fastapi/fastapi/issues/2619) — sync `def` runs in thread pool

### Tertiary (LOW confidence)

- GitHub discussions on sync SQLAlchemy pool pressure under high concurrency — not expected at SPCS scale; monitor if >40 concurrent requests

## Metadata

**Confidence breakdown:**
- Standard stack: HIGH — PyPI verified, STACK.md aligned, matches existing Pydantic/SQLAlchemy versions
- Architecture: HIGH — codebase inspection confirms service seams; Phase 5 workflow ready
- Pitfalls: HIGH — PITFALLS.md + CONTEXT locked async/mutex/path decisions

**Research date:** 2026-06-23
**Valid until:** 2026-07-23 (FastAPI patch releases may update pin; core patterns stable)
