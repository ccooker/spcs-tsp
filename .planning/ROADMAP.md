# Roadmap: SPCS Student Transcript System

## Overview

Deliver the core admin loop for document completeness: stand up a Docker + PostgreSQL stack with validated file mounts, import student rosters from CSV, scan six document folders and link files by naming convention, then report present/missing status per student — all via CLI inside the application container. Import precedes file linking; completeness reporting depends on both.

## Phases

**Phase Numbering:**

- Integer phases (1, 2, 3): Planned milestone work
- Decimal phases (2.1, 2.2): Urgent insertions (marked with INSERTED)

Decimal phases appear between their surrounding integers in numeric order.

- [x] **Phase 1: Foundation** - Docker stack, schema, mount validation, and audit-ready config (completed 2026-06-22)
- [x] **Phase 2: Student Import** - CSV import with validation, upsert, and normalization (completed 2026-06-23)
- [x] **Phase 3: File Discovery & Linking** - Scan six folders and link files to students by convention (completed 2026-06-23)
- [x] **Phase 4: Completeness & Operations** - Missing-doc flags, reports, re-scan, and full CLI workflow (completed 2026-06-24)

## Phase Details

### Phase 1: Foundation

**Goal**: Administrators have a runnable Docker environment with validated file mounts and a database schema ready for student records and document linking
**Mode:** mvp
**Depends on**: Nothing (first phase)
**Requirements**: INFR-01, INFR-02, INFR-03, INFR-04, OPS-02
**Success Criteria** (what must be TRUE):

  1. Admin can start the system with `docker compose up` and PostgreSQL accepts connections from the application service
  2. Application container reads student document files from a read-only volume-mounted `data/Student/` directory
  3. Startup fails fast with a clear error if any of the six document subfolders are missing or the mount is empty/misconfigured
  4. Database schema stores relative file paths (from `Student/` root) resolvable at runtime via configurable `DATA_ROOT`
  5. Database includes `audit_log` table structure ready to record future import and scan events

**Plans**: 4/4 plans complete

Plans:
**Wave 1**

- [x] 01-01-PLAN.md — Docker Compose stack, config, DB connectivity, read-only mount (INFR-01, INFR-02)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 01-02-PLAN.md — SQLAlchemy models and Alembic migrations 001–002 (OPS-02 schema)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 01-03-PLAN.md — Path resolution (INFR-04) and migration integration tests

**Wave 4** *(blocked on Wave 3 completion)*

- [x] 01-04-PLAN.md — Bootstrap pipeline: in-process Alembic audit, mount validation, startup events (INFR-03, OPS-02)

### Phase 2: Student Import

**Goal**: Administrators can import and update student rosters from CSV with reliable row-level validation
**Mode:** mvp
**Depends on**: Phase 1
**Requirements**: STUD-01, STUD-02, STUD-03, STUD-04, STUD-05
**Success Criteria** (what must be TRUE):

  1. Admin can import a CSV with student number, name, class/year, date of birth, gender, contact, and enrollment dates
  2. Rows missing required fields are rejected with row-level error messages — invalid rows are not silently skipped
  3. Re-importing the same CSV upserts students by student number (creates new records, updates existing ones)
  4. Student numbers are stored as normalized text that preserves leading zeros so they match filename conventions
  5. Import finishes with a summary showing accepted, rejected, and updated counts plus listable error details

**Plans**: 3/3 plans complete

Plans:
**Wave 1**

- [x] 02-01-PLAN.md — Valid CSV import end-to-end: normalizer, schema, template, CLI happy path (STUD-01, STUD-04)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 02-02-PLAN.md — Row validation, duplicates, all-or-nothing commit, error reporting (STUD-02, STUD-05)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 02-03-PLAN.md — Re-import upsert, blank-keep-existing, audit, file sanity warning (STUD-01, STUD-03, STUD-05)

### Phase 3: File Discovery & Linking

**Goal**: Administrators can scan document folders and have existing files automatically linked to student records by naming convention
**Mode:** mvp
**Depends on**: Phase 2
**Requirements**: LINK-01, LINK-02, LINK-03, LINK-04, LINK-05
**Success Criteria** (what must be TRUE):

  1. Scan walks all six folders under `data/Student/` and matches files to students using the six naming conventions (Picture, Academic, ECA, Reference, Testimonial, Transcript)
  2. Each matched file is recorded in PostgreSQL with student ID, document type, relative path, and last-scan timestamp
  3. Filename prefix matching is case-insensitive inside the Linux container (e.g., `ac1234.pdf` matches Academic)
  4. Running scan again updates existing links without creating duplicate records
  5. Files on disk with no matching student record are detected and reported as orphans separately from matched links

**Plans**: 3/3 plans complete

Plans:
**Wave 1**

- [x] 03-01-PLAN.md — Shared filename matcher, fixtures, and walk-depth unit tests (LINK-01, LINK-03)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 03-02-PLAN.md — scan_orphans schema, blocking migration, first-scan link + orphan persistence (LINK-01, LINK-02, LINK-05)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 03-03-PLAN.md — Idempotent re-scan, stale links, spcs scan documents CLI (LINK-04)

### Phase 4: Completeness & Operations

**Goal**: Administrators can see document completeness per student and run the full import-scan-report workflow from CLI inside Docker
**Mode:** mvp
**Depends on**: Phase 3
**Requirements**: COMP-01, COMP-02, COMP-03, COMP-04, COMP-05, OPS-01
**Success Criteria** (what must be TRUE):

  1. Each imported student shows present or missing status for all six document types
  2. Missing document types are explicitly recorded in the database — absent files are never silently ignored
  3. Admin can view a completeness report listing all students who have one or more missing document types
  4. Admin can view a per-student document checklist showing present/missing status for all six types with linked file paths where files exist
  5. Admin can trigger an on-demand re-scan to refresh file links after new files arrive on disk
  6. Admin can run import and scan commands via CLI inside the Docker application container

**Plans**: 3/3 plans complete

Plans:
**Wave 1**

- [x] 04-01-PLAN.md — completeness_status view, per-student checklist CLI (COMP-01, COMP-02, COMP-04)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 04-02-PLAN.md — Cohort roster report with filters and sort (COMP-03)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 04-03-PLAN.md — Migration view test, README OPS-01 workflow, COMP-05 gate (OPS-01, COMP-05)

## Progress

**Execution Order:**
Phases execute in numeric order: 1 → 2 → 3 → 4

| Phase | Plans Complete | Status | Completed |
|-------|----------------|--------|-----------|
| 1. Foundation | 4/4 | Complete   | 2026-06-22 |
| 2. Student Import | 3/3 | Complete    | 2026-06-23 |
| 3. File Discovery & Linking | 3/3 | Complete    | 2026-06-23 |
| 4. Completeness & Operations | 3/3 | Complete    | 2026-06-24 |
