# Roadmap: SPCS Student Transcript System

## Milestones

- ✅ **v1.0 MVP** — Phases 1–4 (shipped 2026-06-24)
- ✅ **v2.0 Web Admin & API** — Phases 5–8 (shipped 2026-06-25)

## Overview

v1.0 delivered the CLI admin loop: Docker + PostgreSQL, CSV import, six-folder document scan, and completeness reporting. v2.0 added a combined import-and-scan CLI command, a FastAPI REST layer over existing domain services, and a React SPA admin dashboard with Bento grid layout — all served via updated Docker Compose.

Full milestone details:

- [v1.0 ROADMAP](milestones/v1.0-ROADMAP.md)
- [v2.0 ROADMAP](milestones/v2.0-ROADMAP.md)

## Phases

<details>
<summary>✅ v1.0 MVP (Phases 1–4) — SHIPPED 2026-06-24</summary>

- [x] **Phase 1: Foundation** — Docker, schema, mount validation (4/4 plans)
- [x] **Phase 2: Student Import** — CSV import pipeline with upsert (3/3 plans)
- [x] **Phase 3: File Discovery & Linking** — Six-folder scan and link (3/3 plans)
- [x] **Phase 4: Completeness & Operations** — Reports, re-scan, README workflow (3/3 plans)

</details>

<details>
<summary>✅ v2.0 Web Admin & API (Phases 5–8) — SHIPPED 2026-06-25</summary>

- [x] **Phase 5: Import-Scan Workflow** — Single CLI command runs import then scan (3/3 plans)
- [x] **Phase 6: REST API** — FastAPI endpoints for roster, detail, and operations (4/4 plans)
- [x] **Phase 7: Admin Dashboard Shell** — React SPA with Bento grid served via Docker (4/4 plans)
- [x] **Phase 8: Dashboard Features** — Completeness matrix, search/filter, CSV export (5/5 plans)

</details>

## Progress

| Phase | Milestone | Plans Complete | Status | Completed |
|-------|-----------|----------------|--------|-----------|
| 1. Foundation | v1.0 | 4/4 | Complete | 2026-06-22 |
| 2. Student Import | v1.0 | 3/3 | Complete | 2026-06-23 |
| 3. File Discovery & Linking | v1.0 | 3/3 | Complete | 2026-06-23 |
| 4. Completeness & Operations | v1.0 | 3/3 | Complete | 2026-06-24 |
| 5. Import-Scan Workflow | v2.0 | 3/3 | Complete | 2026-06-24 |
| 6. REST API | v2.0 | 4/4 | Complete | 2026-06-24 |
| 7. Admin Dashboard Shell | v2.0 | 4/4 | Complete | 2026-06-25 |
| 8. Dashboard Features | v2.0 | 5/5 | Complete | 2026-06-25 |
