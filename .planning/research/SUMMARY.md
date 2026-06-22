# Project Research Summary

**Project:** SPCS Student Transcript System
**Domain:** Docker-based student transcript/document management (internal school admin tool)
**Researched:** 2026-06-21
**Confidence:** MEDIUM

## Executive Summary

SPCS is an internal school admin tool for document completeness — not a full SIS or transcript delivery platform. Industry products (GEGI, Regent, Aeries, Genesis) solve similar problems with upload vaults and SIS integration; SPCS's differentiator is **brownfield filesystem discovery**: link thousands of pre-existing files under `data/Student/` by naming convention rather than re-uploading. Experts build this class of system using **metadata-in-database, content-on-filesystem** separation: PostgreSQL owns student records, document links, and completeness state; the filesystem owns file bytes.

The recommended approach is a **CLI-first layered monolith** in Python 3.12: Typer commands (`import`, `scan`, `report`) with sync SQLAlchemy + psycopg 3, Alembic migrations, and Docker Compose (`postgres:17-bookworm` + app container with read-only bind mount). FastAPI and Next.js 16/shadcn Bento UI are deferred until import + scan produce trustworthy completeness data — the API wraps existing domain services; it does not introduce new business logic. This matches how DMS/SIS modules are typically built: batch pipelines first, admin UI second.

The dominant risks are **data integrity at boundaries**, not framework choice. Leading-zero student number mismatches between CSV and filenames, atomic COPY failures on messy school exports, Docker volume mounts silently pointing at empty directories on Windows, and case-sensitive filename matching inside Linux containers are all documented failure modes that can make the system appear "done" while reporting 50%+ false missing documents. Mitigate with staging-table import, canonical ID normalization at both import and scan, mount health checks at startup, relative paths in DB, idempotent upserts, and three-tier document status (present / near_match / missing). FERPA exposure is real even in v1 CLI — design audit_log schema and read-only mounts now; enforce RBAC before any browser access.

## Key Findings

### Recommended Stack

Python 3.12 + uv for dependency management is the strongest fit for v1 batch CSV import, filesystem scanning, and PostgreSQL tooling in one codebase. Typer provides the v1 CLI surface; FastAPI shares Pydantic models when the REST layer arrives. PostgreSQL 17 (not 18 — PGDATA volume layout change) is required. Avoid pandas, Celery, filesystem watchers, and storing file blobs in the DB.

**Core technologies:**
- **Python 3.12 + uv** — single-language runtime with reproducible Docker builds and fast dependency installs
- **Typer 0.26.7** — v1 CLI (`import`, `scan`, `report`) for Docker one-shot batch jobs
- **SQLAlchemy 2.0 + Alembic + psycopg 3** — sync ORM/migrations for v1 CLI; asyncpg added in API phase
- **Pydantic 2.13 + pydantic-settings** — CSV row validation and shared schemas for CLI + future API
- **PostgreSQL 17 (`postgres:17-bookworm`)** — relational student records, join-heavy completeness queries
- **Docker Compose v2** — multi-service orchestration with read-only `data/Student/` bind mount

**Deferred stack (post-v1):** FastAPI 0.138 + uvicorn (Phase 5), Next.js 16 + React 19 + shadcn/ui + TanStack Table (Phase 6). See [STACK.md](./STACK.md) for version matrix and anti-patterns.

### Expected Features

v1 must deliver the core loop: import roster → scan six folders → report missing documents per student per category. Admins expect row-level import errors, explicit missing flags (never silent), idempotent re-scan, and a completeness summary — not just per-student drill-down.

**Must have (table stakes):**
- **Bulk CSV import with validation** — upsert by student number; row-level error reporting
- **Convention-based file linking** — six folders, six filename patterns tied to student number
- **Missing-document flagging per student per type** — Picture, Academic, ECA, Reference, Testimonial, Transcript
- **Completeness summary / audit report** — cohort-level "who is incomplete?" view
- **Re-scan on demand** — idempotent refresh when files arrive on disk
- **Docker Compose + PostgreSQL** — repeatable deployment with volume mount

**Should have (competitive):**
- **Orphan file detection** — files on disk with no matching student record
- **Near-match diagnostics** — wrong extension/prefix surfaced, not silent "missing"
- **Import + scan single workflow** — one command after CSV drop
- **Export completeness CSV** — share gap lists with counselors/registrars
- **Completeness matrix** — student × document-type grid (backend in v1; Bento UI later)

**Defer (v2+):**
- **Web UI with Bento dashboard** — high value, high cost; requires API first
- **Document requirement exceptions** — per-student "not required" overrides
- **RBAC / audit log enforcement** — schema hooks in v1; enforcement before browser access
- **In-app upload, real-time watchers, transcript generation, SIS integration** — explicit anti-features for v1

See [FEATURES.md](./FEATURES.md) for dependency graph and competitor analysis.

### Architecture Approach

Build a **layered monolith** with clear internal boundaries: `domain/` (filename rules, six categories) → `services/` (import, scan, completeness orchestration) → `repositories/` (PostgreSQL) + `infrastructure/` (filesystem scanner). CLI calls services directly; future API is thin delegation. Completeness is **computed from DB** (expected categories LEFT JOIN linked documents), not by re-walking disk on every read.

**Major components:**
1. **CSV import pipeline** — staging table, row validation, upsert students by `student_number`
2. **File scanner / linker** — walk six category folders, match naming conventions, write `student_documents` metadata (relative paths only)
3. **Completeness engine** — derive missing-document flags per student × category; power CLI `report` and future API
4. **Docker Compose stack** — PostgreSQL + app container; read-only bind mount for `data/Student/`
5. **REST API + Admin Web UI** (deferred) — HTTP access and Bento dashboard consuming same services

See [ARCHITECTURE.md](./ARCHITECTURE.md) for data flows, build order, and anti-patterns.

### Critical Pitfalls

1. **Student number normalization mismatch** — Excel strips leading zeros; CSV stores `1234`, files use `001234.jpg`. Store as TEXT; apply identical left-pad normalization at import AND scan; reject ambiguous rows.
2. **Atomic COPY failure** — one bad row rolls back entire import; admins think it succeeded. Use staging table + row-level quarantine to `import_errors`; promote via `ON CONFLICT` upsert; return accepted/rejected/updated counts.
3. **Docker volume silently empty** — Windows bind mounts create empty dirs when path is wrong. Use explicit `--mount` syntax; startup health check verifying six subfolders and non-zero file counts; fail fast.
4. **Case-sensitive filename matching** — Linux container vs Windows NTFS casing. Normalize prefix comparison to uppercase; log near-misses; document canonical patterns (`AC`, `ECA`, `R`, `T`, `TR`).
5. **Absolute paths in DB** — links break across Docker/host environments. Store `relative_path` from `Student/` root; resolve via `DATA_ROOT` env at runtime.
6. **Non-idempotent re-scan** — duplicate links or stale "present" flags after re-import. Upsert on `(student_id, document_type_id)`; track `scan_runs` and `last_seen_at`; never blind `TRUNCATE`.

See [PITFALLS.md](./PITFALLS.md) for FERPA exposure, CSV header drift, orphan detection, and "looks done but isn't" checklist.

## Implications for Roadmap

Based on research, suggested phase structure:

### Phase 1: Foundation — Docker, Schema & Config
**Rationale:** Everything depends on a runnable stack, correct volume mounts, and a schema designed for relative paths and completeness queries from day one.
**Delivers:** Docker Compose (`db` + `app`), Alembic migrations, seeded `document_types` (six categories), `students` / `student_documents` / `scan_runs` / `audit_log` tables, `DATA_ROOT` + `DATABASE_URL` config, mount health check, read-only document volume.
**Addresses:** Docker + PostgreSQL (P1), document type taxonomy, staff-only boundary (schema hooks).
**Avoids:** Empty Docker mount (Pitfall 3), absolute paths in DB (Pitfall 6), FERPA schema gaps (Pitfall 9).

### Phase 2: CSV Import Pipeline
**Rationale:** Scanner requires students in DB for FK integrity; import is the first data boundary where school CSV messiness causes total failure.
**Delivers:** Staging import, header validation, row-level error report, canonical `student_number` normalization, idempotent upsert, import summary (accepted/rejected/updated).
**Uses:** stdlib `csv` + Pydantic validation, sync SQLAlchemy + psycopg 3, Typer `import` command.
**Implements:** ImportService, StudentRepository, staging/error tables.
**Avoids:** Atomic COPY failure (Pitfall 2), normalization mismatch (Pitfall 1), CSV header drift (Pitfall 10), non-idempotent re-import (Pitfall 8).

### Phase 3: File Discovery & Linking
**Rationale:** Core product value — link existing disk files to student records by convention. Depends on Phase 1 schema and Phase 2 roster.
**Delivers:** Filesystem scanner for six folders, FilenameMatcher with category rules, DocumentLinkService upserting relative paths, case normalization, placeholder exclusion (`FileNotExist.txt`), orphan file report, near-match diagnostics.
**Implements:** ScanService, FilesystemScanner, DocumentRepository.
**Avoids:** Case-sensitive mismatch (Pitfall 4), orphan/wrong-student links undetected (Pitfall 5), wrong-file vs missing conflation (Pitfall 7).

### Phase 4: Completeness & Reporting
**Rationale:** Delivers the Core Value — admins see who is incomplete. Requires both import and scan producing trustworthy link state.
**Delivers:** CompletenessService (student × category matrix), CLI `report` command, missing-document flags, scan orchestration (`import && scan && report`), `scan_runs` audit, idempotent re-scan verification.
**Addresses:** Missing-doc flags (P1), completeness summary (P1), re-scan on demand (P1), per-student detail (P1).
**Avoids:** Non-idempotent re-scan (Pitfall 8), filesystem-as-source-of-truth anti-pattern.

### Phase 5: REST API
**Rationale:** Thin HTTP layer over proven domain services — no new business logic. Enables future UI and external integrations.
**Delivers:** FastAPI service sharing SQLAlchemy models and Pydantic schemas, endpoints for students/documents/completeness/scan trigger, asyncpg + AsyncSession, OpenAPI docs, pagination for list endpoints.
**Uses:** FastAPI 0.138, uvicorn, asyncpg (add to stack here, not v1 CLI).
**Implements:** API routes delegating to ImportService, ScanService, CompletenessService.
**Avoids:** API-before-import+scan anti-pattern; FERPA exposure via unauthenticated endpoints.

### Phase 6: Admin Web UI (Bento Dashboard)
**Rationale:** Highest user value but highest cost; only after API exposes trustworthy completeness data.
**Delivers:** Next.js 16 app in `web/`, shadcn/ui Bento grid dashboard, completeness matrix, student search/filter, per-student document detail, scan trigger from UI.
**Uses:** Next.js 16, React 19, Tailwind v4, shadcn/ui, TanStack Table.
**Addresses:** Web UI / Bento dashboard (P2 post-v1), student search & filter, at-a-glance completeness matrix.
**Avoids:** UI built on mock data; direct filesystem access from browser.

### Phase Ordering Rationale

- **Foundation before data pipelines:** Mount validation and relative-path schema prevent the most common "works on my machine" failures before any import code runs.
- **Import before scan:** Filename parsing yields student numbers that must exist in DB; orphans are handled separately, not as silent skips.
- **Scan before completeness:** Missing flags are derived from linked documents, not disk walks at read time.
- **CLI end-to-end before API/UI:** Architecture research and pitfalls both warn against building presentation layers before batch pipelines are trustworthy.
- **Pitfall prevention is phase-embedded:** Normalization spans Phase 2+3; idempotency spans Phase 2+4; FERPA schema in Phase 1, enforcement in Phase 5+6.

### Research Flags

Phases likely needing deeper research during planning:
- **Phase 2:** School SIS CSV export variants, encoding (UTF-8 BOM, Windows-1252), header mapping — run `/gsd-plan-phase --research-phase 2`
- **Phase 3:** Windows/Docker case sensitivity edge cases, actual filename samples from `data/Student/` — run `/gsd-plan-phase --research-phase 3`
- **Phase 6:** Next.js 16 + shadcn Bento block integration, API contract design — run `/gsd-plan-phase --research-phase 6`

Phases with standard patterns (skip research-phase):
- **Phase 1:** Docker Compose + PostgreSQL + Alembic — well-documented, versions pinned in STACK.md
- **Phase 4:** SQL completeness views and CLI reporting — established DMS/SIS pattern
- **Phase 5:** FastAPI over existing services — de facto Python pattern, OpenAPI auto-generated

## Confidence Assessment

| Area | Confidence | Notes |
|------|------------|-------|
| Stack | HIGH | PyPI versions verified; Python/FastAPI/SQLAlchemy ecosystem well-documented; frontend versions MEDIUM |
| Features | MEDIUM | Strong competitor research (GEGI, Regent, Genesis); SPCS v1 scope confirmed in PROJECT.md |
| Architecture | MEDIUM | DMS metadata/content separation is standard; SPCS folder conventions verified locally |
| Pitfalls | MEDIUM | School CSV and Windows/Docker issues well-sourced; some FERPA guidance inferred from higher-ed sources |

**Overall confidence:** MEDIUM

### Gaps to Address

- **Actual CSV format from school SIS:** Research assumes extended fields from PROJECT.md; validate real export headers and encoding during Phase 2 planning/UAT.
- **Student number padding width:** Normalization function needs the school's canonical digit count (4? 6?); sample filenames from `data/Student/` during Phase 2/3.
- **Near-match scope for v1:** Three-tier status (present/near_match/missing) is recommended but may be P2; decide during Phase 3 planning to avoid scope creep vs. admin trust.
- **Next.js 16 frontend specifics:** Stack confidence MEDIUM; pin exact template versions at Phase 6 start.
- **Multi-admin FERPA requirements:** v1 may be single-admin CLI; confirm whether audit_log writes are required before web UI or at first multi-user deployment.

## Sources

### Primary (HIGH confidence)
- [STACK.md](./STACK.md) — PyPI versions, Docker Hub tags, compatibility matrix
- [FEATURES.md](./FEATURES.md) — GEGI Folders Audit, Regent missing-doc reports, Genesis Document Flags, PROJECT.md scope
- [ARCHITECTURE.md](./ARCHITECTURE.md) — DMS metadata/content separation, layered monolith build order
- [PITFALLS.md](./PITFALLS.md) — CSV staging patterns, Docker volume pitfalls, idempotent upsert, FERPA readiness
- [PROJECT.md](../PROJECT.md) — v1 requirements, filename conventions, out-of-scope boundaries

### Secondary (MEDIUM confidence)
- [GEGI Folders Audit](https://gegi.freshdesk.com/support/solutions/articles/24000017935-folders-audit-tracking-the-required-student-documents) — completeness matrix and exception workflow patterns
- [Regent Education — Students With Missing Documents](https://regenteducation.atlassian.net/wiki/spaces/CZ/pages/883556800/Reports+Students+-+With+Missing+Documents) — filterable completeness reporting
- [Elysiate — Idempotent CSV Loads into PostgreSQL](https://www.elysiate.com/blog/idempotent-csv-loads-into-postgresql-patterns-and-pitfalls) — staging table pattern
- [Docker for Win #6013](https://github.com/docker/for-win/issues/6013) — case sensitivity on Windows bind mounts

### Tertiary (LOW confidence)
- FERPA guidance from higher-ed sources — principles apply to K-12 photos/transcripts but regulatory specifics need school counsel validation

---
*Research completed: 2026-06-21*
*Ready for roadmap: yes*
