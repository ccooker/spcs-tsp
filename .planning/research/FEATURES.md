# Feature Research

**Domain:** School student document / transcript management (admin tools)
**Researched:** 2026-06-21
**Confidence:** MEDIUM

## Feature Landscape

### Table Stakes (Users Expect These)

Features school administrators assume exist in any student document management tool. Missing these = product feels incomplete or forces continued manual folder checks.

| Feature | Why Expected | Complexity | Notes |
|---------|--------------|------------|-------|
| **Bulk student import (CSV/spreadsheet)** | Every SIS and school admin tool supports batch onboarding; manual entry does not scale at admission season | MEDIUM | PowerSchool Quick Import, Scoir, Skodefy, Schoolites all offer CSV bulk import with templates. Must validate required fields (student number, name), report row-level errors, and handle duplicate student numbers (update vs reject). |
| **Central student profile / record** | Admins expect one place per student linking identity + documents, not six disconnected folders | LOW | Core entity: student number as stable key. Profile holds demographics (class/year, DOB, contact) and links to discovered files. |
| **Document categorization by type** | Schools organize dossiers into fixed categories (photo, academic, ECA, reference, testimonial, transcript) | LOW | SPCS already defines six categories with folder + naming conventions. System must treat these as first-class document types, not free-form tags. |
| **File-to-student linking by identifier** | Industry standard: filename or ID maps to student record (Genesis: `{student_id}.pdf`; SPCS: `AC{number}.pdf`, etc.) | MEDIUM | Genesis One-Time Importer and DocumentLOK IdentiFile both match files to students by naming convention. SPCS v1 reads existing disk files — linking is the primary value prop. |
| **Missing document detection per student** | Admins need to know what's absent without opening six folders per student | MEDIUM | Table-stakes in GEGI Folders Audit, Genesis Document Flags, NextERP Admission Checklist Report, EnrollWise enrollment tracking. Must flag each category independently. |
| **Search and filter students** | Staff work by class/year/cohort and need to find individuals quickly | LOW | Schoolites, OpenEduCat, Orbund all expose search + filters (class, section, status). Minimum: search by student number/name; filter by class/year and completeness status. |
| **Completeness / audit report (cohort view)** | Registrars run reports across a class to find who is incomplete before deadlines | MEDIUM | GEGI Folders Audit matrix (student rows × document columns with green/red status) is the reference pattern. Export to CSV/Excel expected for follow-up workflows. |
| **Import validation with error reporting** | Bad CSV data must not silently corrupt the database | MEDIUM | Canvas SIS Imports, Scoir, Skodefy all show per-row errors after import. Required: field validation, duplicate detection, partial success with error log. |
| **Scan-on-demand / batch rescan** | Files change on disk; admins re-run discovery after new files arrive | LOW | v1 explicitly excludes real-time watchers; batch rescan is the expected model (Genesis zip importer, DocumentLOK mass indexing). |
| **Role-based staff access** | Internal school tool; not everyone sees all records | MEDIUM | FERPA expectation across Parchment/Scribbles, OpenEduCat, Schoolites. v1 may be single-role; architecture should support admin vs read-only staff later. |
| **Persisted link state in database** | Scan results must survive restarts; admins don't re-scan to answer "what's missing?" | LOW | PostgreSQL stores student records + document links + missing flags. Scan updates DB; queries serve reports. |

### Differentiators (Competitive Advantage)

Features that are not universal but create clear admin value. Align with SPCS core value: instant visibility into existing files vs gaps.

| Feature | Value Proposition | Complexity | Notes |
|---------|-------------------|------------|-------|
| **Convention-based disk discovery (no upload UI)** | Admins already maintain `data/Student/` folders; system meets them where files live instead of forcing re-upload | MEDIUM | Most commercial tools assume upload-to-cloud (Parchment ScribFolders, Schoolites). Zero-upload linking from a mounted volume is simpler for brownfield schools with existing folder discipline — SPCS differentiator for v1. |
| **Visual dossier completeness matrix** | At-a-glance green/red grid (student × document type) cuts review time vs per-student drill-down | MEDIUM | GEGI Folders Audit is the gold standard: checkmark/green = present, cross/red = missing, triangle = needs re-upload. High impact when web UI arrives (Bento grid). |
| **Orphan / unmatched file detection** | Surfaces files on disk that don't map to any student (typos in filenames, withdrawn students) | MEDIUM | Genesis SIS has dedicated "Orphans" subtab; unmatched imports renamed `.error`. Prevents silent data loss and helps fix naming mistakes. |
| **Per-student document exceptions** | Some students legitimately lack a category (exchange student, waived requirement) | MEDIUM | GEGI "Document is not Required" exception prevents false red flags. Without this, completeness reports cry wolf and admins ignore them. |
| **Duplicate file handling per category** | Multiple files matching same convention (e.g., two `AC12345.pdf`) need explicit policy | LOW | Genesis allows multiple files per doc type in one import. SPCS should detect and surface duplicates rather than silently overwriting. |
| **Dossier completeness score / summary** | "4/6 documents present" per student enables sorting by most incomplete | LOW | Derived from missing flags. Useful default sort for admin dashboard. |
| **Re-scan reconciliation** | Idempotent scans: new files linked, removed files flagged, no duplicate DB rows | MEDIUM | Distinguishes mature tooling from one-shot scripts. Required for operational trust. |
| **Configurable required document rules** | Which categories are mandatory may vary by program or graduation stage | HIGH | GEGI supports rules: once per student, per group, per graduation. SPCS v1 has fixed six categories; configurability is a v2 differentiator vs hard-coded lists. |
| **Document-controlled student flags** | Auto-flag students in SIS when documents missing (Genesis Document Flags) | HIGH | Integrates dossier completeness into broader workflows. Defer until SIS integration exists. |
| **Audit trail (import + scan history)** | Who ran import/scan, when, how many records changed — accreditors ask for this | MEDIUM | OpenEduCat logs field changes. For SPCS: log import batches and scan runs with counts (linked, missing, orphan). |

### Anti-Features (Commonly Requested, Often Problematic)

Features that seem attractive but conflict with SPCS scope, constraints, or admin reality.

| Feature | Why Requested | Why Problematic | Alternative |
|---------|---------------|-----------------|-------------|
| **Full SIS replacement** | "One system for everything" | Grades, attendance, fees, scheduling explode scope; SPCS is document dossier tooling | Integrate with existing SIS via CSV import; stay focused on document linking |
| **Transcript generation / editing** | Registrars want to produce official transcripts | Requires grade/credit engine, template designer, accreditation formatting — different product | Link existing transcript PDFs (`TR{number}.pdf`); defer generation indefinitely |
| **Student / parent self-service portal** | Families upload and track their own documents | EnrollWise/Blackbaud pattern adds auth, notifications, UX surface; SPCS is staff-only v1 | Staff-operated tool; portal only if school explicitly expands scope |
| **Real-time filesystem watching** | "Auto-update when files land" | Docker volume watchers are brittle, race-prone, resource-heavy; PROJECT.md explicitly defers | Batch scan on demand or scheduled cron job |
| **Web UI before backend correctness** | Admins want a dashboard immediately | Linking/import bugs hidden behind UI erode trust; v1 validates data layer first | CLI/API + reports first; Bento grid UI after scan/link proven |
| **In-app file upload (v1)** | Convenient for missing documents | v1 reads existing disk structure; upload duplicates storage and bypasses naming conventions | Flag missing docs; staff add files to folders using existing convention, then rescan |
| **Cloud document migration / OCR** | "Go paperless" vendor pitch | Parchment/DocumentLOK digitization is a multi-month project; OCR adds ML cost and error | Index existing digital files by path; no content parsing needed |
| **Automated email/SMS reminders to families** | EnrollWise, Clustdoc chase missing docs automatically | Requires contact data hygiene, template management, delivery infrastructure; staff tool doesn't need this | Export missing-docs report; staff follow up manually |
| **Generic enterprise ECM (HR, finance, board)** | DocumentLOK sells district-wide DMS | Scope creep; different retention rules and audiences | Student dossier folders only |
| **Complex multi-step approval workflows** | Admission modules want principal → registrar sign-off chains | iSchoolCloud/Clustdoc admission flows don't match ongoing dossier maintenance | Simple verified/present/missing states; no workflow engine in v1 |
| **Content search inside PDFs** | "Find all transcripts mentioning AP courses" | Full-text indexing is expensive; filename/category metadata suffices for v1 | Filter by document type + student metadata only |

## Feature Dependencies

```
[Student CSV Import]
    └──requires──> [PostgreSQL Student Records]
                       └──requires──> [Import Validation Engine]

[Filesystem Scan]
    └──requires──> [Student Records] (match by student number)
    └──requires──> [Document Type Configuration] (folder + naming rules)
                       └──requires──> [Category Schema: Picture, Academic, ECA, Reference, Testimonial, Transcript]

[File-to-Student Linking]
    └──requires──> [Filesystem Scan]
    └──requires──> [Student Records]

[Missing Document Flags]
    └──requires──> [File-to-Student Linking]
    └──requires──> [Document Type Configuration]

[Completeness / Audit Report]
    └──requires──> [Missing Document Flags]
    └──requires──> [Search/Filter Students]

[Orphan File Detection]
    └──requires──> [Filesystem Scan]
    └──enhances──> [File-to-Student Linking] (surfaces unmatched files)

[Per-Student Exceptions]
    └──requires──> [Missing Document Flags]
    └──enhances──> [Completeness / Audit Report] (reduces false positives)

[Web Admin Dashboard (future)]
    └──requires──> [Completeness / Audit Report]
    └──requires──> [API Layer over DB]
    └──enhances──> [Visual Dossier Matrix]

[Re-scan Reconciliation]
    └──requires──> [File-to-Student Linking]
    └──conflicts──> [Naive Full Replace] (must not delete links without policy)

[Document-Controlled SIS Flags]
    └──requires──> [SIS Integration]
    └──conflicts──> [v1 Scope] (defer)
```

### Dependency Notes

- **Missing Document Flags requires File-to-Student Linking:** Cannot know what's missing until scan attempts match each category's naming pattern per student.
- **Filesystem Scan requires Student Records:** Filename parsing yields student number; record must exist (or file becomes orphan).
- **Completeness Report requires Missing Document Flags:** Report is an aggregation of per-student, per-category boolean state.
- **Per-Student Exceptions enhances Completeness Report:** Without exceptions, admins workaround by ignoring reports — exceptions keep signal trustworthy.
- **Web Dashboard requires API Layer:** PROJECT.md defers UI; all v1 features must be reachable via CLI/API for later Bento grid consumption.
- **Re-scan Reconciliation conflicts with Naive Full Replace:** Deleting all links and re-inserting loses history and breaks idempotency; use upsert + stale detection instead.

## MVP Definition

### Launch With (v1)

Minimum viable product — validates core value: "import students, scan folders, see what's missing."

- [ ] **CSV student import** — Batch load student records with validation and error reporting; foundation for all linking
- [ ] **Document type configuration (six categories)** — Picture, Academic, ECA, Reference, Testimonial, Transcript with folder paths and naming patterns (`{n}.jpg`, `AC{n}.pdf`, etc.)
- [ ] **Filesystem scan + link** — Walk `data/Student/` subfolders, match files to students by convention, persist paths in PostgreSQL
- [ ] **Missing document flags** — For each student × category, explicitly record present vs missing (never silent skip)
- [ ] **Batch rescan** — Re-run discovery after files added to disk; idempotent updates
- [ ] **Completeness query / report** — List students with missing categories; filter by class/year; export-friendly output

### Add After Validation (v1.x)

Features to add once core scan/link/report loop is trusted.

- [ ] **Orphan file report** — Files on disk with no matching student record
- [ ] **Duplicate file detection** — Multiple matches for same student + category
- [ ] **Per-student document exceptions** — Mark category as "not required" for specific students
- [ ] **Import/update merge policy** — CSV re-import updates existing students vs rejects duplicates (explicit behavior)
- [ ] **Scan/import audit log** — Timestamped run history with counts
- [ ] **CLI polish** — Human-readable summary tables for terminal use before web UI

### Future Consideration (v2+)

Defer until product-market fit with school admins.

- [ ] **Web admin dashboard (Bento grid)** — Visual matrix, search, drill-down to student dossier
- [ ] **Role-based access control** — Admin vs read-only staff
- [ ] **Configurable document requirements** — Rules varying by program, graduation stage, or cohort
- [ ] **Scheduled automatic scan** — Cron-triggered rescan (not real-time watch)
- [ ] **SIS two-way sync** — Beyond CSV import; live integration with PowerSchool/Genesis/etc.
- [ ] **Document preview / download via UI** — Serve linked files through authenticated API
- [ ] **Re-upload / version tracking** — GEGI-style "document changed, needs re-sign" detection
- [ ] **Staff notifications** — Internal alerts when cohort completeness drops below threshold

## Feature Prioritization Matrix

| Feature | User Value | Implementation Cost | Priority |
|---------|------------|---------------------|----------|
| CSV student import | HIGH | MEDIUM | P1 |
| Filesystem scan + link by convention | HIGH | MEDIUM | P1 |
| Missing document flags (6 categories) | HIGH | LOW | P1 |
| Completeness report / export | HIGH | LOW | P1 |
| Batch rescan (idempotent) | HIGH | MEDIUM | P1 |
| Import validation + error log | HIGH | MEDIUM | P1 |
| Orphan file detection | MEDIUM | LOW | P2 |
| Duplicate file detection | MEDIUM | LOW | P2 |
| Per-student exceptions | MEDIUM | MEDIUM | P2 |
| Scan/import audit log | MEDIUM | LOW | P2 |
| Search/filter by class/year | HIGH | LOW | P2 |
| Dossier completeness score | MEDIUM | LOW | P2 |
| Web dashboard (Bento grid) | HIGH | HIGH | P3 |
| Role-based access | MEDIUM | MEDIUM | P3 |
| Configurable document rules | MEDIUM | HIGH | P3 |
| Document preview API | MEDIUM | MEDIUM | P3 |
| SIS live integration | LOW (v1) | HIGH | P3 |

**Priority key:**
- P1: Must have for launch
- P2: Should have, add when possible
- P3: Nice to have, future consideration

## Competitor Feature Analysis

| Feature | GEGI | Genesis SIS | Parchment/Scribbles | EnrollWise | SPCS Approach |
|---------|------|-------------|---------------------|------------|---------------|
| Bulk student import | ✓ (native SIS) | ✓ | ✓ (enrollment) | ✓ (applications) | CSV → PostgreSQL (v1) |
| Document type config | ✓ (admin-configurable rules) | ✓ (doc type codes) | ✓ (cumulative folders) | ✓ (dynamic by application) | Fixed 6 categories + naming conventions (v1) |
| Missing doc tracking | ✓ Folders Audit matrix | ✓ Document Flags | Partial (folder completeness) | ✓ checklist + reminders | Per-student/category flags (P1) |
| File linking method | Upload + generated docs | Zip import by student ID filename | Cloud upload / scan service | Family portal upload | **Disk scan, no upload** (differentiator) |
| Orphan handling | — | ✓ Orphans subtab | — | — | P2 orphan report |
| Per-student exceptions | ✓ "Not required" | — | — | — | P2 |
| Audit/completeness report | ✓ cohort filters | ✓ export | ✓ search | ✓ dashboard | CLI/API report (P1), UI later |
| Transcript generation | — | — | ✓ (Parchment credentials) | — | **Out of scope** — link existing PDFs |
| Parent/student portal | — | — | Partial | ✓ | **Out of scope** v1 |
| Real-time sync | — | — | Cloud-based | ✓ | Batch rescan only |

## Sources

- [GEGI Folders Audit — required document tracking](https://gegi.freshdesk.com/support/solutions/articles/24000017935-folders-audit-tracking-the-required-student-documents) — completeness matrix, exceptions, upload rules (HIGH relevance)
- [Genesis SIS — Manage Student Documents / Document Flags / Orphans](https://support-sis.genesisedu.com/support/solutions/articles/151000075889-manage-student-documents) — orphan files, missing doc flags (HIGH relevance)
- [Genesis SIS — One Time Document Upload](https://support-sis.genesisedu.com/support/solutions/articles/151000075886-one-time-document-upload) — filename = student ID convention (HIGH relevance)
- [Parchment / Scribbles K-12 records management](https://www.parchment.com/blog/new-to-parchment-learn-all-about-scribbles-software-records-management-and-enrollment-solutions/) — cumulative folders, cloud archive (MEDIUM — different deployment model)
- [DocumentLOK — IdentiFile mass indexing, file audits](https://www.documentlok.com/) — convention-based filing, completeness queries (MEDIUM)
- [EnrollWise — K-12 enrollment document management](https://www.enrollwise.ly/feature/k-12-enrollment-document-management/) — missing doc tracking, reminders (MEDIUM — enrollment-focused)
- [OpenEduCat SIS — document attachment, audit trail, transcript generation](https://openeducat.org/features/student-information-system/) — table stakes SIS features (MEDIUM)
- [Schoolites SIS — bulk import, document storage, 360° profile](https://schoolites.com/services/student-information-system) — admin UX expectations (MEDIUM)
- [PowerSchool Quick Import](https://ps.powerschool-docs.com/pssis-admin/latest/quick-import) — bulk import patterns (MEDIUM)
- [Scoir bulk student import](https://help.scoir.com/article/0jgbjz1c5c-new-bulk-add-and-update-students) — CSV validation requirements (MEDIUM)
- [NextERP Admission Checklist Report](https://helpcenter.nexterp.in/helpcenter/how-can-i-track-missing-admission-documents-for-new-students/) — missing document report pattern (MEDIUM)
- [Blackbaud Student Checklists](https://webfiles-sc1.blackbaud.com/files/support/helpfiles/education/higher-ed/content/ems-student-checklists.html) — checklist assignment model (LOW — higher-ed admission)
- [SPCS PROJECT.md](../PROJECT.md) — scope constraints and v1 requirements (HIGH — authoritative for this project)

---
*Feature research for: SPCS Student Transcript System — admin document/transcript management*
*Researched: 2026-06-21*
