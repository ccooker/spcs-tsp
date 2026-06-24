# Phase 6: REST API - Context

**Gathered:** 2026-06-23
**Status:** Ready for planning

<domain>
## Phase Boundary

Administrators can access completeness data and trigger operations via HTTP. Phase 6 delivers INFR-05, API-01, API-02, and API-03 — FastAPI on Docker Compose with health check, paginated student roster with completeness status, per-student document checklist (six types, present/missing, paths), POST triggers for CSV import and document scan with operation summaries, and OpenAPI at `/docs`. No React UI (Phase 7), no Bento dashboard (Phase 7–8), no RBAC/auth (ENH-04), no multipart CSV upload, no file download/serving, no near-match diagnostics (ENH-02).

</domain>

<decisions>
## Implementation Decisions

### Import Input (API-03)
- **D-01:** **Mounted path only** — import trigger accepts a filesystem path on the mounted templates volume; no multipart upload (aligns with REQUIREMENTS.md out-of-scope: disk-native workflow, no in-app upload).
- **D-02:** **Templates directory only** — reject paths outside `/app/data/templates`; validate resolved path stays under that directory to prevent traversal.
- **D-03:** **Optional path with default** — omit `path` in request body → default to `/app/data/templates/students.csv`.
- **D-04:** **JSON request body** — `POST` with `Content-Type: application/json` and optional `{ "path": "..." }`.

### Operation Response Timing (API-03)
- **D-05:** **Async + poll** — `POST` import/scan/workflow endpoints return **202 Accepted** with run ID(s) immediately; client polls status until complete. Do not block HTTP until import/scan finishes.
- **D-06:** **Separate run status endpoints** — `GET /import-runs/{id}` and `GET /scan-runs/{id}` poll existing `import_runs` / `scan_runs` tables (mirrors CLI run IDs).
- **D-07:** **Combined workflow: two run IDs** — `POST /workflow/import-and-scan` returns both `import_run_id` and `scan_run_id` in the 202 response; poll each separately (consistent with Phase 5 D-10, no workflow-level run ID).
- **D-08:** **Scan mutex — 409 on concurrent scan** — if a scan is already in progress (CLI or API), second `POST /scan` (or scan leg of workflow) returns **409 Conflict**; import may proceed independently unless planner adds import mutex.

### Read Endpoints (API-01, API-02) — Inherited from Prior Phases
- **D-09:** **Services-only routes** — FastAPI handlers call `CompletenessService`, `StudentImportService`, `DocumentScanService`, and `ImportScanWorkflow`; no ad-hoc SQL in `src/spcs/api/`.
- **D-10:** **Roster shape matches CLI** — score as `4/6`, status `Complete`/`Incomplete`, `missing_types` as comma-separated display names, sort lowest-score-first (Phase 4 D-06–D-12).
- **D-11:** **Checklist shape matches CLI** — six rows per student, `Present`/`Missing` status, path column shows `relative_path` or `MISSING` (Phase 4 D-14–D-16).
- **D-12:** **Class/year query filters** — `GET /students?class=&year=` maps to existing `CompletenessService.get_cohort()` filters.

### Infrastructure (INFR-05)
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

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements & Roadmap
- `.planning/REQUIREMENTS.md` — INFR-05, API-01, API-02, API-03; out-of-scope (no upload, no RBAC)
- `.planning/ROADMAP.md` — Phase 6 goal, success criteria (health, paginated roster, detail, POST ops, /docs)
- `.planning/PROJECT.md` — v2.0 stack (FastAPI + React SPA), build order, core value

### Prior Phase Context
- `.planning/phases/04-completeness-operations/04-CONTEXT.md` — Cohort/checklist formats, score `4/6`, filters, Present/MISSING
- `.planning/phases/05-import-scan-workflow/05-CONTEXT.md` — ImportScanWorkflow, two run IDs, skip scan on import failure

### Research & Architecture
- `.planning/research/STACK.md` — FastAPI 0.138, uvicorn, `/api/v1/*`, sync routes, `app.frontend()` (Phase 7)
- `.planning/research/ARCHITECTURE.md` — Layered monolith, thin API routes, endpoint sketch, data flow diagrams
- `.planning/research/FEATURES.md` — API-01/02/03 feature dependencies, pagination/filter guidance
- `.planning/research/PITFALLS.md` — No logic in routes, async POST, BackgroundTasks limits, mutex, path traversal

### Live Services & Models
- `src/spcs/services/completeness.py` — `get_cohort()`, `get_checklist()`, `CohortRow`, `ChecklistRow`
- `src/spcs/services/student_import.py` — `StudentImportService.run(path)` → `ImportResult`
- `src/spcs/services/document_scan.py` — `DocumentScanService.run()` → `ScanResult`
- `src/spcs/services/import_scan_workflow.py` — `ImportScanWorkflow.run()` → `ImportScanResult`
- `src/spcs/models/import_runs.py` — Import run audit/status for polling
- `src/spcs/models/scan_runs.py` — Scan run audit/status for polling
- `src/spcs/db/session.py` — `SessionLocal`; add `get_db()` for FastAPI Depends
- `docker-compose.yml` — Current app service (no HTTP port yet); templates mount at `/app/data/templates`

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- **`CompletenessService`:** Read-only cohort and checklist queries already match API-01/02 shapes; add pagination wrapper in service or route layer.
- **`ImportScanWorkflow`:** Combined import+scan orchestration ready for `POST /workflow/import-and-scan` (Phase 5 D-04).
- **`ImportResult` / `ScanResult` / `ImportScanResult`:** Typed dataclasses with run IDs and metric counts for 202 response bodies and poll endpoints.
- **`import_runs` / `scan_runs` tables:** Existing audit trail for async status polling (D-06).

### Established Patterns
- **Service layer boundary:** Business logic in `services/`; CLI is thin — API follows same pattern (PITFALLS #1).
- **Sync SQLAlchemy:** All services use sync `SessionLocal`; FastAPI `def` routes (D-13).
- **Relative paths in DB:** API returns stored `relative_path` strings; no filesystem serving in v2.
- **Exit/failure semantics:** Import failure skips scan (Phase 5 D-05); import committed if scan fails (D-06).

### Integration Points
- **New `src/spcs/api/` package** — FastAPI app, routers, deps, Pydantic schemas.
- **`pyproject.toml`** — add `fastapi`, `uvicorn[standard]`.
- **`docker-compose.yml` + entrypoint** — expose HTTP port, uvicorn process, healthcheck on `/api/health`.
- **Phase 7 dashboard** — consumes `/api/v1/students`, detail, and async operation triggers; relative URLs same-origin in prod.

</code_context>

<specifics>
## Specific Ideas

- Disk-native import path keeps parity with `docker compose exec` workflow — dashboard "Refresh" triggers scan/import on mounted data, not browser upload.
- Async 202 + poll prevents proxy timeouts and duplicate scan clicks during long filesystem walks.
- Two run IDs for combined workflow preserves Phase 5 CLI output model and avoids new schema.

</specifics>

<deferred>
## Deferred Ideas

- **Endpoint layout & roster pagination** — not discussed; planner discretion per Claude's Discretion (research suggests separate operation routes and offset pagination).
- **Multipart CSV upload** — user chose mounted path only; browser upload deferred post-v2 if needed.
- **Unified `/jobs/{id}` abstraction** — user chose separate import-runs/scan-runs endpoints.
- **RBAC / API keys (ENH-04)** — deferred; trusted network only in v2.0.
- **React SPA / Bento UI (Phases 7–8)** — API is transport layer only this phase.

</deferred>

---

*Phase: 6-REST API*
*Context gathered: 2026-06-23*
