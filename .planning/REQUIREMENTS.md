# Requirements: SPCS Student Transcript System

**Defined:** 2026-06-21
**Core Value:** Administrators can import a batch of students and immediately see which document files exist and which are missing — without manually checking six folders per student.

## v1 Requirements

### Infrastructure

- [ ] **INFR-01**: System runs via Docker Compose with PostgreSQL and an application service container
- [ ] **INFR-02**: Application reads student document files from a volume-mounted `data/Student/` directory (read-only mount in container)
- [ ] **INFR-03**: Startup validates that all six document subfolders exist (Picture, Academic, ECA, Reference, Testimonial, Transcript) and fails fast if mount is empty or misconfigured
- [ ] **INFR-04**: Database stores relative file paths (from `Student/` root), resolved at runtime via configurable `DATA_ROOT`

### Student Records

- [x] **STUD-01**: Admin can import students from a CSV file with fields: student number, name, class/year, date of birth, gender, contact, enrollment dates
- [x] **STUD-02**: Import validates required fields per row and rejects invalid rows with row-level error messages (does not silently skip)
- [x] **STUD-03**: Import upserts students by student number (create new, update existing on re-import)
- [x] **STUD-04**: Student numbers are stored as text with consistent normalization (preserves leading zeros) so they match filename conventions
- [x] **STUD-05**: Import returns a summary: accepted, rejected, updated counts plus downloadable/listable error details

### File Linking

- [x] **LINK-01**: System scans six folders under `data/Student/` and matches files to students by naming convention:
  - Picture: `{student_number}.jpg`
  - Academic: `AC{student_number}.pdf`
  - ECA: `ECA{student_number}.pdf`
  - Reference: `R{student_number}.pdf`
  - Testimonial: `T{student_number}.pdf`
  - Transcript: `TR{student_number}.pdf`
- [x] **LINK-02**: Matched files are linked in PostgreSQL with student ID, document type, relative path, and last-scan timestamp
- [x] **LINK-03**: Filename matching is case-insensitive for prefixes (AC, ECA, R, T, TR) inside the Linux container
- [x] **LINK-04**: Re-scan is idempotent — running scan again updates links without duplicating records
- [x] **LINK-05**: Scan detects orphan files (on disk with no matching student record) and reports them separately

### Completeness

- [x] **COMP-01**: System flags each of the six document types as present or missing per student
- [x] **COMP-02**: Missing document types are explicitly recorded — never silently ignored
- [x] **COMP-03**: Admin can view a completeness report listing students with any missing document types
- [x] **COMP-04**: Admin can view per-student document checklist showing present/missing status for all six types with linked file paths where present
- [x] **COMP-05**: Admin can trigger an on-demand re-scan to refresh file links after new files arrive on disk

### Operations

- [x] **OPS-01**: Admin can run import and scan via CLI commands inside the Docker application container
- [ ] **OPS-02**: Database schema includes audit_log table structure for future FERPA compliance (scan/import events recorded)

## v2 Requirements

Deferred to future release. Tracked but not in current roadmap.

### API

- **API-01**: REST API exposes student list with completeness status
- **API-02**: REST API exposes per-student document detail and missing-document flags
- **API-03**: REST API triggers import and scan operations

### Web UI

- **UI-01**: Admin web dashboard with enterprise Bento grid layout
- **UI-02**: Completeness matrix view (students × document types)
- **UI-03**: Student search and filter by number, name, class, completeness status
- **UI-04**: Export completeness report as CSV

### Enhancements

- **ENH-01**: Single command workflow: import CSV then scan in one operation
- **ENH-02**: Near-match diagnostics for misnamed files (wrong prefix/extension)
- **ENH-03**: Per-student document requirement exceptions ("not required for this student")
- **ENH-04**: Role-based access control for staff users
- **ENH-05**: Scheduled scan via cron (no real-time filesystem watcher)

## Out of Scope

| Feature | Reason |
|---------|--------|
| Web UI in v1 | User deferred UI to post-v1; backend import + linking first |
| Student/parent self-service portal | Staff/admin internal tool only |
| In-app file upload | v1 reads existing files from disk; upload adds storage complexity |
| Real-time filesystem watching | On-demand/cron scan sufficient; watchers are OS-specific and fragile in Docker |
| Transcript generation/editing | System links existing `TR{n}.pdf` files; does not create documents |
| Full SIS replacement | Document completeness module only — not attendance, grades, fees |
| Storing file bytes in PostgreSQL | Files on disk; DB stores metadata and paths only |
| AI document classification | Naming conventions are strict; report unmatched files instead |
| Blockchain/credential delivery | Out of product scope |

## Traceability

Which phases cover which requirements. Updated during roadmap creation.

| Requirement | Phase | Status |
|-------------|-------|--------|
| INFR-01 | Phase 1 | Pending |
| INFR-02 | Phase 1 | Pending |
| INFR-03 | Phase 1 | Pending |
| INFR-04 | Phase 1 | Pending |
| OPS-02 | Phase 1 | Pending |
| STUD-01 | Phase 2 | Complete |
| STUD-02 | Phase 2 | Complete |
| STUD-03 | Phase 2 | Complete |
| STUD-04 | Phase 2 | Complete |
| STUD-05 | Phase 2 | Complete |
| LINK-01 | Phase 3 | Complete |
| LINK-02 | Phase 3 | Complete |
| LINK-03 | Phase 3 | Complete |
| LINK-04 | Phase 3 | Complete |
| LINK-05 | Phase 3 | Complete |
| COMP-01 | Phase 4 | Complete |
| COMP-02 | Phase 4 | Complete |
| COMP-03 | Phase 4 | Complete |
| COMP-04 | Phase 4 | Complete |
| COMP-05 | Phase 4 | Complete |
| OPS-01 | Phase 4 | Complete |

**Coverage:**

- v1 requirements: 21 total
- Mapped to phases: 21
- Unmapped: 0 ✓

---
*Requirements defined: 2026-06-21*
*Last updated: 2026-06-21 after roadmap creation*
