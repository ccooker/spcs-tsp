# Walking Skeleton — SPCS Student Transcript System

**Phase:** 1
**Generated:** 2026-06-21

## Capability Proven End-End

An administrator runs `docker compose up --build` and the application container auto-migrates PostgreSQL, validates the read-only `data/Student/` mount, writes startup events to `audit_log`, and stays alive for `docker compose exec app` CLI work in later phases.

## Architectural Decisions

| Decision | Choice | Rationale |
|---|---|---|
| Framework | Python 3.12 + uv package manager | Locked in research; reproducible Docker builds via `uv sync --frozen` |
| CLI | Typer (stub console script in Phase 1) | Full import/scan commands arrive Phases 2–4; same entry pattern |
| Data layer | PostgreSQL 17 (`postgres:17-bookworm`) + SQLAlchemy 2.0 + Alembic + psycopg 3 | Required stack; Alembic-only schema (no initdb.d DDL) |
| Config | pydantic-settings (`DATABASE_URL`, `DATA_ROOT`) | Typed env loading; `.env.example` for dev setup |
| Auth | None in Phase 1 (`actor='system'` in audit_log) | Staff CLI tool; user identity deferred to Phase 4 |
| Deployment target | Docker Compose v2 (local dev on Windows via Docker Desktop WSL2) | Matches school admin workflow; no published DB port |
| File storage | Host bind mount `./data/Student:/data/Student:ro` | Files stay on disk; DB stores relative paths only |
| Container lifecycle | Long-running idle (`tail -f /dev/null`) after startup checks | Enables `docker compose exec app` for later CLI phases |
| Directory layout | `src/spcs/{config,db,models,services}/` layered monolith | Matches ARCHITECTURE.md; CLI calls services, not inline shell logic |

## Stack Touched in Phase 1

- [x] Project scaffold (pyproject.toml, uv lock, Ruff/pytest config)
- [x] Routing — N/A (no HTTP server in v1 foundation; bootstrap module instead)
- [x] Database — Alembic migrations create full v1 schema; startup writes to `audit_log`
- [x] UI — N/A (CLI/Docker only in v1; web UI deferred)
- [x] Deployment — documented local full-stack run: `docker compose up --build`

## Out of Scope (Deferred to Later Slices)

- CSV import and student upsert (Phase 2)
- File scanning and document linking (Phase 3)
- Completeness reports and full CLI workflow (Phase 4)
- REST API endpoints (v2)
- Web dashboard / Bento grid UI (v2)
- HTTP server in app container
- CLI user identity in audit_log (Phase 4)
- Mount re-validation before scan command (Phase 3; hooks prepared in Phase 1 config)

## Subsequent Slice Plan

Each later phase adds one vertical slice on top of this skeleton without altering its architectural decisions:

- **Phase 2:** Admin imports student CSV with validation and upsert into `students` table
- **Phase 3:** Admin scans six document folders and links files to students by naming convention
- **Phase 4:** Admin views completeness reports and runs full import-scan-report CLI workflow
