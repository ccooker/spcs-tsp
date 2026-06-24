# SPCS Student Transcript System

## What This Is

A Docker-based student transcript management system for school administrators. It imports student records from CSV into PostgreSQL, scans a local folder structure for student documents (photos, academic records, ECA, references, testimonials, transcripts), and links file paths to each student record. The first deliverable focuses on data import and file discovery/linking; web UI and API layers follow.

Built for internal staff use at a school (SPCS). Document files live under `data/Student/` with predictable naming conventions tied to student numbers.

## Core Value

Administrators can import a batch of students and immediately see which document files exist and which are missing — without manually checking six folders per student.

## Requirements

### Validated

- [x] Import student records from CSV into PostgreSQL — Validated in Phase 2
- [x] Scan `data/Student/` subfolders and link existing files to students by naming convention — Validated in Phase 3
- [x] Apply filename conventions (Picture `.jpg`, Academic `AC`, ECA, Reference, Testimonial, Transcript prefixes) — Validated in Phase 3
- [x] Idempotent re-scan with stale link reconciliation — Validated in Phase 3
- [x] Orphan file detection (files on disk with no matching student) — Validated in Phase 3
- [x] Flag missing document types per student (which categories have no matching file) — Validated in Phase 4
- [x] Completeness reports and per-student document checklists — Validated in Phase 4
- [x] Full CLI workflow (import + scan + report) — Validated in Phase 4
- [x] Run as Docker services with PostgreSQL — Validated in Phase 4

### Active

_None — v1.0 MVP complete._

### Out of Scope

- Web UI — deferred to post-v1 (enterprise Bento grid layout planned)
- Public/student-facing access — staff/admin only
- File upload via UI — v1 reads existing files from disk only
- Transcript generation/editing — system links existing files, does not create documents
- Real-time file watching — v1 uses scan-on-demand or batch scan, not filesystem watchers

## Context

- **Data location:** `C:\@code\spcs-tsp\data\Student\` with subfolders: Picture, Academic, ECA, Reference, Testimonial, Transcript
- **Existing folder structure** is already in place; files follow strict naming by student number
- **Users:** School admins/staff — internal tool, no student self-service in v1
- **Deployment:** Docker Compose with PostgreSQL, API service, and (later) web frontend
- **Brownfield note:** Workspace contains GSD/Cursor tooling only; application code is greenfield

## Constraints

- **Tech stack:** PostgreSQL required; Docker required; API + web planned but v1 module is import + file linking backend
- **File access:** Files read from local `data/Student/` path (Docker volume mount in deployment)
- **Import format:** CSV with extended student fields
- **Missing files:** Must flag absent document types per student — do not silently ignore
- **UI (future):** Enterprise look with Bento grid layout when web front-end is built

## Key Decisions

| Decision | Rationale | Outcome |
|----------|-----------|---------|
| CSV import for student records | Batch onboarding of existing student data | Validated Phase 2 |
| v1 = scan + DB link only (no web) | Focus first module on getting existing files linked correctly | Validated Phase 3 |
| Flag missing files per category | Admins need visibility into incomplete student dossiers | Validated Phase 4 |
| Enterprise Bento grid UI (future) | User preference for admin dashboard aesthetic | — Pending |
| Python 3.12 + Typer CLI + SQLAlchemy | Research-selected stack for import/scan/report workloads | Validated Phase 2–4 |
| Admin/staff only | Internal school operations, not student-facing | Validated Phase 4 |

## Evolution

This document evolves at phase transitions and milestone boundaries.

**After each phase transition** (via `/gsd-transition`):
1. Requirements invalidated? → Move to Out of Scope with reason
2. Requirements validated? → Move to Validated with phase reference
3. New requirements emerged? → Add to Active
4. Decisions to log? → Add to Key Decisions
5. "What This Is" still accurate? → Update if drifted

**After each milestone** (via `/gsd-complete-milestone`):
1. Full review of all sections
2. Core Value check — still the right priority?
3. Audit Out of Scope — reasons still valid?
4. Update Context with current state

---
*Last updated: 2026-06-24 after Phase 4 (Completeness & Operations) complete — v1.0 MVP shipped*
