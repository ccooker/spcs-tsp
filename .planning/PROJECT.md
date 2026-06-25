# SPCS Student Transcript System

## What This Is

A Docker-based student transcript management system for school administrators. It imports student records from CSV into PostgreSQL, scans a local folder structure for student documents (photos, academic records, ECA, references, testimonials, transcripts), and links file paths to each student record. Administrators use a CLI workflow, a FastAPI REST API, and a React admin dashboard to refresh data, review completeness, filter cohorts, and export reports.

Built for internal staff use at a school (SPCS). Document files live under `data/Student/` with predictable naming conventions tied to student numbers.

## Core Value

Administrators can import a batch of students and immediately see which document files exist and which are missing — without manually checking six folders per student.

## Current State (v2.0 shipped 2026-06-25)

- **Stack:** Python 3.12, Typer CLI, FastAPI + uvicorn, React 19 + Vite 8 SPA, SQLAlchemy + Alembic, PostgreSQL 17, Docker Compose
- **CLI workflow:** `spcs import-and-scan` (recommended) → `spcs report student|roster`
- **REST API:** FastAPI on port 8000 — health, paginated roster/detail, async import/scan/workflow triggers, CSV export
- **Web dashboard:** Same-origin SPA on port 8000 — Bento home, completeness matrix, student search/filter, detail drill-down, CSV export
- **Coverage:** 95+ tests green in Docker (unit + integration) plus vitest component tests for filter/export flows
- **v1.0:** All 21 requirements shipped (see `.planning/milestones/v1.0-REQUIREMENTS.md`)
- **v2.0:** All 11 requirements shipped (see `.planning/milestones/v2.0-REQUIREMENTS.md`)

## Next Milestone Goals

Planning not started. Candidates from deferred backlog:

- Phase 01 manual UAT (7 pending scenarios from v1.0)
- ENH-02 near-match diagnostics for misnamed files
- ENH-03 per-student document requirement exceptions
- ENH-04 role-based access control
- ENH-05 scheduled scan via cron
- Phase 08 browser verification (sticky matrix columns, CSV download UX)

## Requirements

### Validated

- ✓ Docker Compose stack with PostgreSQL and validated read-only document mount — v1.0
- ✓ Mount validation for six document subfolders with fail-fast startup — v1.0
- ✓ Relative path resolution via configurable `DATA_ROOT` — v1.0
- ✓ Audit log schema and startup/import/scan event recording — v1.0
- ✓ CSV student import with row-level validation and upsert — v1.0
- ✓ Student number normalization preserving leading zeros — v1.0
- ✓ Six-folder document scan with naming-convention matching — v1.0
- ✓ Idempotent re-scan with stale link reconciliation — v1.0
- ✓ Orphan file detection — v1.0
- ✓ Per-student and cohort completeness reports — v1.0
- ✓ Full CLI workflow documented in README — v1.0
- ✓ Single import+scan CLI command (`spcs import-and-scan`) — v2.0
- ✓ FastAPI REST API with health endpoint and Docker HTTP exposure (INFR-05) — v2.0
- ✓ REST API student roster with completeness (API-01) — v2.0
- ✓ REST API per-student checklist detail (API-02) — v2.0
- ✓ REST API async import/scan/workflow triggers with polling (API-03) — v2.0
- ✓ React admin dashboard with Bento grid layout (UI-01, INFR-06) — v2.0
- ✓ Completeness matrix view (UI-02) — v2.0
- ✓ Student search and filter (UI-03) — v2.0
- ✓ CSV export from dashboard (UI-04) — v2.0

### Active

(None — start fresh requirements with `/gsd-new-milestone`)

### Out of Scope

- RBAC / authentication — internal staff tool on trusted network; ENH-04 deferred until external exposure
- Real-time filesystem watching — on-demand/cron scan sufficient; ENH-05 deferred
- In-app file upload — reads existing disk files; upload adds storage complexity
- Student/parent self-service portal — staff/admin internal tool only
- Transcript generation/editing — system links existing files; does not create documents
- Full SIS replacement — document completeness module only
- Storing file bytes in PostgreSQL — files on disk; DB stores metadata and paths only
- Near-match diagnostics (ENH-02) — deferred; v1 flags present/missing only

## Context

- **Data location:** `data/Student/` with subfolders: Picture, Academic, ECA, Reference, Testimonial, Transcript
- **Users:** School admins/staff — internal tool, no student self-service
- **Deployment:** Docker Compose with PostgreSQL; HTTP on port 8000 serves API + built SPA (same-origin, no CORS)
- **Deferred at v2.0 close:** Phase 01 manual UAT (7 scenarios), Phase 08 browser verification (sticky matrix + CSV download) — see STATE.md

## Constraints

- **Tech stack:** PostgreSQL required; Docker required
- **File access:** Files read from local `data/Student/` path (Docker volume mount in deployment)
- **Import format:** CSV with extended student fields
- **Missing files:** Must flag absent document types per student — do not silently ignore

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| CSV import for student records | Batch onboarding of existing student data | ✓ Good — Phase 2 |
| v1 = CLI scan + DB link only (no web) | Focus first module on getting existing files linked correctly | ✓ Good — Phases 3–4 |
| Flag missing files per category | Admins need visibility into incomplete student dossiers | ✓ Good — Phase 4 |
| Python 3.12 + Typer CLI + SQLAlchemy | Research-selected stack for import/scan/report workloads | ✓ Good — Phases 2–4 |
| COALESCE upsert preserves blanks on re-import | Avoid wiping optional fields on partial CSV updates | ✓ Good — Phase 2 |
| Shared filename_matcher module | Single source of truth for import sanity + scan | ✓ Good — Phase 3 |
| Enterprise Bento grid UI | User preference for admin dashboard aesthetic | ✓ Good — Phase 7 |
| FastAPI REST API | Expose CLI backend to web dashboard and external consumers | ✓ Good — Phase 6 |
| Same-origin SPA + API on port 8000 | Avoid CORS complexity for internal deployment | ✓ Good — Phase 7 |
| Daemon threads for async API operations | Simple 202/poll pattern without background task framework | ✓ Good — Phase 6 |
| Admin/staff only | Internal school operations, not student-facing | ✓ Good — Phase 4 |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each milestone** (via `/gsd-complete-milestone`):

1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---

*Last updated: 2026-06-25 after v2.0 milestone*
