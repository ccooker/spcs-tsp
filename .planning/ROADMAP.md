# Roadmap: SPCS Student Transcript System

## Milestones

- ✅ **v1.0 MVP** — Phases 1–4 (shipped 2026-06-24)
- 🚧 **v2.0 Web Admin & API** — Phases 5–8 (in progress)

## Overview

v1.0 delivered the CLI admin loop: Docker + PostgreSQL, CSV import, six-folder document scan, and completeness reporting. v2.0 adds a combined import-and-scan CLI command, a FastAPI REST layer over existing domain services, and a React SPA admin dashboard with Bento grid layout — all served via updated Docker Compose.

Full v1.0 phase details: [milestones/v1.0-ROADMAP.md](milestones/v1.0-ROADMAP.md)

## Phases

<details>
<summary>✅ v1.0 MVP (Phases 1–4) — SHIPPED 2026-06-24</summary>

- [x] **Phase 1: Foundation** — Docker, schema, mount validation (4/4 plans)
- [x] **Phase 2: Student Import** — CSV import pipeline with upsert (3/3 plans)
- [x] **Phase 3: File Discovery & Linking** — Six-folder scan and link (3/3 plans)
- [x] **Phase 4: Completeness & Operations** — Reports, re-scan, README workflow (3/3 plans)

</details>

### 🚧 v2.0 Web Admin & API (In Progress)

**Milestone Goal:** Give school administrators a browser-based dashboard and REST API on top of the existing CLI backend.

- [x] **Phase 5: Import-Scan Workflow** — Single CLI command runs import then scan (completed 2026-06-24)
- [x] **Phase 6: REST API** — FastAPI endpoints for roster, detail, and operations (completed 2026-06-24)
- [x] **Phase 7: Admin Dashboard Shell** — React SPA with Bento grid served via Docker (completed 2026-06-25)
- [x] **Phase 8: Dashboard Features** — Completeness matrix, search/filter, CSV export (completed 2026-06-25)

## Phase Details

### Phase 5: Import-Scan Workflow

**Goal**: Administrators can refresh roster and document links in one CLI step
**Depends on**: Phase 4 (v1.0 completeness operations)
**Requirements**: ENH-01
**Success Criteria** (what must be TRUE):

  1. Admin can run a single CLI command that imports a CSV then scans all six document folders
  2. Command prints a combined summary with import counts (accepted/rejected/updated) and scan counts (linked/orphans/stale)
  3. Re-running the command is idempotent — same outcome as running `import students` then `scan documents` separately
  4. README documents the combined workflow as the recommended admin refresh path

**Plans**: 3/3 plans complete

Plans:
**Wave 1**

- [x] 05-01-PLAN.md — ImportScanWorkflow service + unit tests (orchestration policy D-04–D-08)

**Wave 2** *(blocked on Wave 1 completion)*

- [x] 05-02-PLAN.md — Top-level import-and-scan CLI + integration tests (D-01–D-03, D-07–D-12)

**Wave 3** *(blocked on Wave 2 completion)*

- [x] 05-03-PLAN.md — README OPS-01 restructure (combo primary, advanced subsection D-13–D-16)

### Phase 6: REST API

**Goal**: Administrators can access completeness data and trigger operations via HTTP
**Depends on**: Phase 5
**Requirements**: INFR-05, API-01, API-02, API-03
**Success Criteria** (what must be TRUE):

  1. Admin can reach the API health endpoint on the configured Docker Compose HTTP port
  2. Admin can GET a paginated student roster with per-student completeness status via REST
  3. Admin can GET per-student document detail showing all six document types as present or missing with file paths
  4. Admin can POST to trigger CSV import and document scan operations via REST and receive operation summaries
  5. OpenAPI documentation is accessible at `/docs` for endpoint discovery

**Plans**: 4/4 plans complete

Plans:
**Wave 1**

- [x] 06-01-PLAN.md — FastAPI skeleton, health endpoint, Docker HTTP (INFR-05, D-13–D-16)
- [x] 06-02-PLAN.md — Service begin/execute split + scan mutex (API-03 prep, D-05/D-08)

**Wave 2** *(blocked on 06-01)*

- [x] 06-03-PLAN.md — Paginated roster + student checklist reads (API-01, API-02, D-09–D-12)

**Wave 3** *(blocked on 06-01, 06-02)*

- [x] 06-04-PLAN.md — POST import/scan/workflow + run polling (API-03, D-01–D-08)

### Phase 7: Admin Dashboard Shell

**Goal**: Administrators can open a browser dashboard with enterprise Bento grid layout
**Depends on**: Phase 6
**Requirements**: INFR-06, UI-01
**Success Criteria** (what must be TRUE):

  1. Admin can open the React admin dashboard in a browser via the Docker Compose URL
  2. Dashboard displays an enterprise Bento grid layout with summary widgets (cohort stats, recent activity)
  3. Dashboard loads live student and completeness data from the REST API (not mock data)
  4. Layout is usable on desktop browser with clear navigation between dashboard sections

**Plans**: 4/4 plans complete

Plans:
**Wave 1**

- [x] 07-01-PLAN.md — Vite React scaffold, API client, cohort-stats utilities (D-18, D-22, D-04)
- [x] 07-02-PLAN.md — Latest import/scan run read endpoints (D-17)

**Wave 2** *(blocked on Wave 1)*

- [x] 07-03-PLAN.md — app.frontend(), Docker web stage, README browser URL (D-19, INFR-06)
- [x] 07-04-PLAN.md — Bento dashboard UI: sidebar, tiles, preview table, activity panel (UI-01, D-01–D-16)

**UI hint**: yes

### Phase 8: Dashboard Features

**Goal**: Administrators can analyze, filter, and export completeness data in the browser
**Depends on**: Phase 7
**Requirements**: UI-02, UI-03, UI-04
**Success Criteria** (what must be TRUE):

  1. Admin can view a completeness matrix showing students × six document types with present/missing indicators
  2. Admin can search and filter students by student number, name, class, and completeness status
  3. Admin can drill into per-student document detail from the matrix or search results
  4. Admin can export the current completeness report as a CSV file from the dashboard

**Plans**: 4/5 plans complete (1 gap-closure pending)

Plans:
**Wave 1**

- [x] 08-01-PLAN.md — Backend API: q/status filters, matrix booleans, meta, CSV export (UI-02–04, D-11–D-19)

**Wave 2** *(blocked on 08-01)*

- [x] 08-02-PLAN.md — Shared filter bar, routing, sidebar nav, API client extensions (UI-03–04, D-01–D-03, D-09–D-12, D-16)

**Wave 3** *(blocked on 08-01, 08-02)*

- [x] 08-03-PLAN.md — Completeness matrix and Students list pages (UI-02–03, D-04–D-08, D-14)

**Wave 4** *(blocked on 08-02, 08-03)*

- [x] 08-04-PLAN.md — Student detail drill-down, Export page, NeedsAttentionTable row click (UI-02–04, D-13–D-16)

**Wave 5** *(gap closure — blocked on 08-02, 08-04)*

- [ ] 08-05-PLAN.md — Fix debounce clear race (CR-01), export stale search (WR-01), 404 back link filter preservation (WR-02)

**UI hint**: yes

## Progress

**Execution Order:**
Phases execute in numeric order: 5 → 6 → 7 → 8

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 1. Foundation | v1.0 | 4/4 | Complete | 2026-06-22 |
| 2. Student Import | v1.0 | 3/3 | Complete | 2026-06-23 |
| 3. File Discovery & Linking | v1.0 | 3/3 | Complete | 2026-06-23 |
| 4. Completeness & Operations | v1.0 | 3/3 | Complete | 2026-06-24 |
| 5. Import-Scan Workflow | v2.0 | 3/3 | Complete    | 2026-06-24 |
| 6. REST API | v2.0 | 4/4 | Complete    | 2026-06-24 |
| 7. Admin Dashboard Shell | v2.0 | 4/4 | Complete    | 2026-06-25 |
| 8. Dashboard Features | v2.0 | 4/4 | Complete   | 2026-06-25 |
