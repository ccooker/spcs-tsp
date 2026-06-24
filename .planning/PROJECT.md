# SPCS Student Transcript System



## What This Is



A Docker-based student transcript management system for school administrators. It imports student records from CSV into PostgreSQL, scans a local folder structure for student documents (photos, academic records, ECA, references, testimonials, transcripts), and links file paths to each student record. v1.0 ships as a CLI-only admin workflow inside Docker; web UI and REST API are planned for v2.



Built for internal staff use at a school (SPCS). Document files live under `data/Student/` with predictable naming conventions tied to student numbers.



## Core Value



Administrators can import a batch of students and immediately see which document files exist and which are missing — without manually checking six folders per student.



## Current State (v2.0 in progress — Phase 6 complete 2026-06-24)

- **Stack:** Python 3.12, Typer CLI, FastAPI + uvicorn, SQLAlchemy + Alembic, PostgreSQL 17, Docker Compose
- **CLI workflow:** `spcs import-and-scan` (recommended) → `spcs report student|roster`
- **REST API:** FastAPI on port 8000 — health, student roster/detail, async import/scan/workflow (Phase 6)
- **Coverage:** 95+ tests green in Docker (unit + integration)
- **v1.0:** All 21 requirements shipped (see `.planning/milestones/v1.0-REQUIREMENTS.md`)



## Current Milestone: v2.0 Web Admin & API

**Goal:** Give school administrators a browser-based dashboard and REST API on top of the existing CLI backend.

**Target features:**
- FastAPI REST API (API-01–03): student list with completeness, per-student detail, import/scan triggers
- React SPA with Bento grid dashboard (UI-01–04): completeness matrix, search/filter, CSV export
- Single import+scan CLI command (ENH-01)
- Docker Compose updated to serve HTTP (API + static frontend)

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

- ✓ Single import+scan CLI command (`spcs import-and-scan`) — Phase 5
- ✓ FastAPI REST API with health endpoint and Docker HTTP exposure (INFR-05) — Phase 6
- ✓ REST API student roster with completeness (API-01) — Phase 6
- ✓ REST API per-student checklist detail (API-02) — Phase 6
- ✓ REST API async import/scan/workflow triggers with polling (API-03) — Phase 6



### Active

- [ ] **UI-01**: Admin web dashboard with enterprise Bento grid layout
- [ ] **UI-02**: Completeness matrix view (students × document types)
- [ ] **UI-03**: Student search and filter by number, name, class, completeness status
- [ ] **UI-04**: Export completeness report as CSV



### Out of Scope



- Web UI in v1 — now in scope for v2.0 (Bento grid dashboard)

- Public/student-facing access — staff/admin only

- File upload via UI — v1 reads existing files from disk only

- Transcript generation/editing — system links existing files, does not create documents

- Real-time file watching — v1 uses scan-on-demand, not filesystem watchers



## Context



- **Data location:** `data/Student/` with subfolders: Picture, Academic, ECA, Reference, Testimonial, Transcript

- **Users:** School admins/staff — internal tool, no student self-service in v1

- **Deployment:** Docker Compose with PostgreSQL; v2.0 adds HTTP server (FastAPI) + React SPA

- **Deferred at v1.0 close:** Phase 01 manual UAT scenarios (7 pending — see STATE.md)



## Constraints



- **Tech stack:** PostgreSQL required; Docker required

- **File access:** Files read from local `data/Student/` path (Docker volume mount in deployment)

- **Import format:** CSV with extended student fields

- **Missing files:** Must flag absent document types per student — do not silently ignore



## Key Decisions



| Decision | Rationale | Outcome |

|----------|-----------|---------|

| CSV import for student records | Batch onboarding of existing student data | ✓ Good — Phase 2 |

| v1 = CLI scan + DB link only (no web) | Focus first module on getting existing files linked correctly | ✓ Good — Phase 3–4 |

| Flag missing files per category | Admins need visibility into incomplete student dossiers | ✓ Good — Phase 4 |

| Python 3.12 + Typer CLI + SQLAlchemy | Research-selected stack for import/scan/report workloads | ✓ Good — Phases 2–4 |

| COALESCE upsert preserves blanks on re-import | Avoid wiping optional fields on partial CSV updates | ✓ Good — Phase 2 |

| Shared filename_matcher module | Single source of truth for import sanity + scan | ✓ Good — Phase 3 |

| Enterprise Bento grid UI | User preference for admin dashboard aesthetic | — Pending v2.0 |
| FastAPI REST API | Expose CLI backend to web dashboard and external consumers | — Pending v2.0 |

| Admin/staff only | Internal school operations, not student-facing | ✓ Good — Phase 4 |



## Evolution



This document evolves at phase transitions and milestone boundaries.



**After each milestone** (via `/gsd-complete-milestone`):

1. Full review of all sections

2. Core Value check — still the right priority?

3. Audit Out of Scope — reasons still valid?

4. Update Context with current state



---

*Last updated: 2026-06-24 after Phase 6 REST API complete*

