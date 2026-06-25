# Requirements: SPCS Student Transcript System

**Defined:** 2026-06-23
**Milestone:** v2.0 Web Admin & API
**Core Value:** Administrators can import a batch of students and immediately see which document files exist and which are missing — without manually checking six folders per student.

## v2.0 Requirements

Requirements for v2.0 release. Each maps to roadmap phases.

### API

- [x] **API-01**: Admin can view paginated student roster with completeness status via REST API
- [x] **API-02**: Admin can view per-student document checklist (six types, present/missing, file paths) via REST API
- [x] **API-03**: Admin can trigger CSV import and document scan via REST API

### Web UI

- [x] **UI-01**: Admin web dashboard with enterprise Bento grid layout
- [ ] **UI-02**: Completeness matrix view (students × document types)
- [ ] **UI-03**: Student search and filter by number, name, class, completeness status
- [ ] **UI-04**: Admin can export completeness report as CSV from dashboard

### Enhancements

- [x] **ENH-01**: Admin can run import then scan in one CLI command (`spcs import-and-scan` or equivalent)

### Infrastructure

- [x] **INFR-05**: Docker Compose serves FastAPI on configured HTTP port with health check
- [x] **INFR-06**: Docker Compose serves React admin dashboard accessible in browser

## Future Requirements

Deferred to post-v2.0. Tracked but not in current roadmap.

### Enhancements

- **ENH-02**: Near-match diagnostics for misnamed files (wrong prefix/extension)
- **ENH-03**: Per-student document requirement exceptions ("not required for this student")
- **ENH-04**: Role-based access control for staff users
- **ENH-05**: Scheduled scan via cron (no real-time filesystem watcher)

### Operations

- **OPS-03**: Phase 01 manual UAT scenarios (7 pending from v1.0)

## Out of Scope

| Feature | Reason |
|---------|--------|
| RBAC / authentication in v2.0 | Internal staff tool on trusted network; ENH-04 deferred; add before external exposure |
| Real-time filesystem watching | On-demand/cron scan sufficient; ENH-05 deferred |
| In-app file upload | v2 reads existing disk files; upload adds storage complexity |
| Student/parent self-service portal | Staff/admin internal tool only |
| Transcript generation/editing | System links existing files; does not create documents |
| Full SIS replacement | Document completeness module only |
| Storing file bytes in PostgreSQL | Files on disk; DB stores metadata and paths only |
| Near-match diagnostics (ENH-02) | Deferred to reduce v2.0 scope; v1 flags present/missing only |

## Traceability

| Requirement | Phase | Status |
|-------------|-------|--------|
| ENH-01 | Phase 5 | Complete |
| INFR-05 | Phase 6 | Complete |
| API-01 | Phase 6 | Complete |
| API-02 | Phase 6 | Complete |
| API-03 | Phase 6 | Complete |
| INFR-06 | Phase 7 | Complete |
| UI-01 | Phase 7 | Complete |
| UI-02 | Phase 8 | Pending |
| UI-03 | Phase 8 | Pending |
| UI-04 | Phase 8 | Pending |

**Coverage:**

- v2.0 requirements: 11 total
- Mapped to phases: 11 ✓
- Unmapped: 0

---
*Requirements defined: 2026-06-23*
*Last updated: 2026-06-23 after v2.0 roadmap creation*
