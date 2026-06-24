# Milestones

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
