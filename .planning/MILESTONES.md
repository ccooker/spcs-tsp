# Milestones

## v2.0 Web Admin & API (Shipped: 2026-06-25)

**Phases completed:** 4 phases, 16 plans, 43 tasks

**Timeline:** 2026-06-23 → 2026-06-25 (2 days) | **Git range:** v1.0 → HEAD (129 commits, 161 files, +30,566 LOC)

**Known deferred items at close:** 2 (see STATE.md Deferred Items)

**Key accomplishments:**

- Shared import-then-scan orchestrator encoding D-04–D-08 failure policy with constructor DI and five green unit tests
- Top-level `spcs import-and-scan` Typer command delegating to ImportScanWorkflow with dual Rich tables and integration tests proving observational equivalence to sequential commands
- OPS-01 restructured to lead with `spcs import-and-scan` as recommended refresh, reports as step 2, and individual import/scan under Advanced / step-by-step (D-13–D-16)
- FastAPI 0.138 with sync health route at /api/v1/health, uvicorn entrypoint, and Compose port 8000 with urllib healthcheck
- begin/execute split on import and scan services with shared scan mutex and workflow helpers for API 202 Accepted responses
- Paginated GET /api/v1/students and per-student checklist detail with Pydantic DTOs, CompletenessService delegation, and CLI-parity integration tests
- Async 202 REST triggers for CSV import, document scan, and combined workflow with path traversal guard, scan mutex 409, and run status polling via daemon threads.
- Vite 8 + React 19 SPA with Tailwind 4, shadcn/ui primitives, dev /api proxy, and tested cohort aggregation utilities mirroring Phase 6 API schemas
- Read-only GET /import-runs/latest and /scan-runs/latest endpoints with D-16 404 contracts and integration tests for dashboard activity panel
- Same-origin SPA + API on port 8000 via app.frontend(), Node 22 Docker web stage, and integration tests proving API precedence
- Enterprise Bento dashboard home with live React Query data — sidebar shell, traffic-light stat tiles, needs-attention table, and import/scan activity panel
- Server-side roster filtering, six document presence booleans, meta dropdowns, and streaming CSV export matching CLI columns
- URL-synced filter bar with debounced search, filtered roster API client, four-item sidebar nav, and page route shells for Matrix, Students, and Export
- Sticky completeness matrix with green/red doc icons and flat students roster table, both fed by server-side filtered roster queries with row-click drill-down
- Dedicated student detail checklist page, filter-aware CSV export panel, and dashboard Needs Attention row navigation completing D-13 through D-18
- Filter debounce race, export search sync, and 404 back-link fixes with vitest regression coverage

---

## v1.0 MVP (Shipped: 2026-06-24)

**Phases completed:** 4 phases, 13 plans, 38 tasks

**Known deferred items at close:** 1 (see STATE.md Deferred Items)

**Key accomplishments:**

- Full v1 PostgreSQL schema as SQLAlchemy models plus Alembic revisions 001–002 with six seeded document types and JSONB audit_log
- INFR-04 path resolution with traversal guard plus Alembic head verification against live Compose Postgres
- In-process Alembic bootstrap with scan_depth-aware mount validation and structured audit_log startup events
- Typer `spcs import students` CLI with 6-digit student number normalization, strict CSV header gate, staging validation, and PostgreSQL upsert happy path
- Full CSV validation pipeline with in-batch duplicate quarantine, all-or-nothing commit, persistent import_errors, and Rich CLI error tables
- COALESCE blank-keep-existing upsert with import lifecycle audit events and post-import file sanity warning via Rich CLI
- Shared filename_matcher with case-insensitive regex parsing, canonical duplicate tie-break, recursive Picture walk, and lowercase extension normalization — proven by 9 green unit tests
- DocumentScanService walks six fixture folders, upserts student_documents links, replaces scan_orphans per run — proven by green integration tests against Postgres
- Stale link reconciliation with resolve_document_path, spcs scan documents Rich summary, and shared matcher in import sanity check — 56 tests green in Docker
- PostgreSQL completeness_status view with six explicit present/missing rows per student and `spcs report student` Rich checklist CLI
- Flat cohort completeness report via `get_cohort` aggregation and `spcs report roster` Rich table with class/year filters and lowest-score-first sort
- README OPS-01 Docker admin workflow, completeness_status migration view assertion, and COMP-05 re-scan gate via idempotent scan integration test

---
