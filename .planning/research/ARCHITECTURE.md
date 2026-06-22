# Architecture Research

**Domain:** Docker-based student transcript/document management (school admin, internal)
**Researched:** 2026-06-21
**Confidence:** MEDIUM

## Standard Architecture

### System Overview

School document management systems anchor on a **student entity** in a relational database, with **files stored on disk** (or object storage) and **metadata + links stored in PostgreSQL**. The SPCS v1 pattern is a **batch pipeline monolith**: CSV import establishes student records, a filesystem scanner discovers files by naming convention, and a completeness layer flags missing categories. API and web UI are thin read layers added later.

```
┌─────────────────────────────────────────────────────────────────────────┐
│                     Presentation (Phase 3+, deferred)                    │
├─────────────────────────────────────────────────────────────────────────┤
│  ┌──────────────────────┐         ┌──────────────────────────────────┐  │
│  │   Web UI (Bento)     │  HTTP   │   Admin CLI / batch commands     │  │
│  │   (future)           │ ──────► │   import · scan · report         │  │
│  └──────────┬───────────┘         └──────────────┬───────────────────┘  │
│             │                                     │                      │
├─────────────┴─────────────────────────────────────┴──────────────────────┤
│                        Application / Domain Layer                          │
├─────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐  ┌───────────────┐  │
│  │ CSV Import  │  │ File Scan   │  │ Completeness│  │ REST API      │  │
│  │ Pipeline    │  │ & Linker    │  │ Engine      │  │ (future)      │  │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘  └───────┬───────┘  │
│         │                │                │                  │           │
├─────────┴────────────────┴────────────────┴──────────────────┴───────────┤
│                        Data Access (Repositories)                          │
├─────────────────────────────────────────────────────────────────────────┤
│  ┌─────────────────────────────────────────────────────────────────────┐ │
│  │                     PostgreSQL (metadata + links)                      │ │
│  │  students · document_types · student_documents · import_runs ·       │ │
│  │  scan_runs · completeness derived views                              │ │
│  └─────────────────────────────────────────────────────────────────────┘ │
├─────────────────────────────────────────────────────────────────────────┤
│                        File Storage (volume mount)                       │
│  data/Student/{Picture,Academic,ECA,Reference,Testimonial,Transcript}/    │
│  Files named by student number: {n}.jpg, AC{n}.pdf, ECA{n}.pdf, ...      │
└─────────────────────────────────────────────────────────────────────────┘
```

**Docker Compose services (v1 minimal → v2 expanded):**

| Service | v1 | v2+ | Role |
|---------|----|-----|------|
| `db` | ✓ | ✓ | PostgreSQL with healthcheck, init migrations |
| `app` | ✓ | ✓ | Same image: CLI entrypoint + future API server |
| `web` | — | ✓ | Static/SSR frontend container |
| `redis` / worker | — | optional | Only if scan/import moves async at scale |

For v1 scale (single school, batch admin use), **skip Redis/workers**. Run import and scan as **CLI commands inside the `app` container** (`docker compose run --rm app import …`, `docker compose run --rm app scan …`). This matches Docker's one-concern-per-container guidance while sharing domain logic across CLI and future API ([Docker Compose best practices](https://docs.docker.com/build/building/best-practices/), [Compose startup order](https://docs.docker.com/compose/how-tos/startup-order/)).

### Component Responsibilities

| Component | Responsibility | Typical Implementation |
|-----------|----------------|------------------------|
| **PostgreSQL + migrations** | Canonical schema, constraints, indexes, derived views for completeness | Alembic/Flyway migrations; `pg_isready` healthcheck |
| **Student registry** | Source of truth for student identity (`student_number` PK), CSV fields | `students` table; upsert on import |
| **Document type catalog** | Six fixed categories + filename pattern per type | `document_types` seed table or enum + config map |
| **CSV import pipeline** | Parse CSV → validate → stage → merge students idempotently | Staging table + `INSERT … ON CONFLICT` ([bulk import pattern](https://webdelo.com/blog/bulk-insert-postgresql-go)) |
| **File scanner / linker** | Walk mounted `data/Student/` subfolders; match files to student + type; store relative path | Stateless directory walk; no file content in DB ([FAL/TYPO3 file metadata model](https://docs.typo3.org/m/typo3/reference-coreapi/10.4/en-us/ApiOverview/Fal/Architecture/Database.html)) |
| **Completeness engine** | For each student × required type, flag present/missing; support audit reports | SQL view or materialized query; mirrors education DMS "folder audit" ([DocumentLOK](https://www.documentlok.com/), [GEGI Folders Audit](https://gegi.freshdesk.com/support/solutions/articles/24000017935-folders-audit-tracking-the-required-student-documents)) |
| **CLI / ops layer** | Orchestrate batch workflows for admins without UI | Subcommands: `import`, `scan`, `report`, `status` |
| **REST API (future)** | Read-only queries: student list, document status, missing report | Thin handlers over repositories; no business logic duplication |
| **Web UI (future)** | Bento dashboard: completeness matrix, drill-down per student | Consumes API only; never reads filesystem directly |

### Component Boundaries (what talks to what)

```
┌──────────────┐     SQL      ┌──────────────────┐
│ Import       │─────────────►│ PostgreSQL       │
│ Pipeline     │              │ (students, runs) │
└──────────────┘              └────────▲─────────┘
                                       │ SQL
┌──────────────┐   read-only   ┌───────┴──────────┐
│ File Scanner │──filesystem──►│ student_documents │
│ / Linker     │   (volume)    │ + scan_runs      │
└──────────────┘               └────────▲─────────┘
        │                               │ SQL
        │  never writes                 │
        │  students table               │
        └───────────────────────────────┘
                                       │
┌──────────────┐     SQL      ┌────────┴─────────┐
│ Completeness │◄────────────│ joins students  │
│ Engine       │              │ × types × docs   │
└──────┬───────┘              └──────────────────┘
       │ SQL (read)
       ▼
┌──────────────┐     HTTP     ┌──────────────────┐
│ REST API     │◄─────────────│ Web UI (future)  │
│ (future)     │              └──────────────────┘
└──────────────┘
```

**Hard boundaries:**

- **Scanner → DB:** Writes only `student_documents` and `scan_runs`. Never creates students from filenames alone (orphan files logged, not auto-enrolled).
- **Import → DB:** Writes only `students` and `import_runs`. Does not touch filesystem.
- **Completeness → DB:** Read-only computation over existing rows; no filesystem access.
- **API/UI → DB:** Read-only in v1; all mutations go through CLI batch jobs until upload is in scope.
- **Filesystem:** Read-only mount in v1; path stored as relative path from mount root for portability across host/container.

## Recommended Project Structure

```
spcs-tsp/
├── docker-compose.yml          # db + app services, volume mounts, healthchecks
├── Dockerfile                  # app image (CLI + API entrypoints)
├── .env.example                # DATABASE_URL, DATA_ROOT, POSTGRES_*
├── data/                       # Host bind mount (gitignored content)
│   └── Student/
│       ├── Picture/
│       ├── Academic/
│       ├── ECA/
│       ├── Reference/
│       ├── Testimonial/
│       └── Transcript/
├── migrations/                 # SQL or Alembic revisions
│   └── versions/
├── src/
│   ├── config/                 # env, document type catalog, path constants
│   │   └── document_types.py   # 6 categories + filename templates
│   ├── db/                     # connection pool, session, base models
│   ├── models/                 # ORM: Student, DocumentType, StudentDocument, ImportRun, ScanRun
│   ├── repositories/           # SQL access; one repo per aggregate
│   │   ├── students.py
│   │   ├── documents.py
│   │   └── completeness.py
│   ├── services/               # domain logic (no HTTP, no argparse)
│   │   ├── csv_import.py       # validate → stage → merge
│   │   ├── file_scanner.py     # walk folders, match patterns, upsert links
│   │   └── completeness.py     # missing-doc computation
│   ├── cli/                    # argparse/click commands → call services
│   │   └── commands/
│   │       ├── import_students.py
│   │       ├── scan_files.py
│   │       └── report.py
│   └── api/                    # Phase 2+: FastAPI/Express routes (thin)
│       └── routes/
├── tests/
│   ├── unit/                   # filename parsing, CSV validation
│   ├── integration/            # DB + temp fixture dirs
│   └── fixtures/
│       ├── sample.csv
│       └── Student/            # minimal folder tree for scan tests
└── scripts/
    └── init-db.sh              # optional docker-entrypoint helper
```

### Structure Rationale

- **`config/document_types`:** Centralizes the six SPCS filename conventions (`{n}.jpg`, `AC{n}.pdf`, etc.). Scanner and completeness both import from here — single source of truth for category rules.
- **`services/` vs `cli/`:** Batch import and scan are testable without Docker or CLI parsing. Future API reuses the same services ([layered architecture pattern](https://github.com/MCMXCVIII-XXI/miha-taskflow)).
- **`repositories/`:** Isolates SQL from domain rules; completeness queries stay maintainable as joins grow.
- **`data/` outside image:** Files never COPY into the container; bind mount preserves existing school folder layout and allows admins to drop files on the host.

## Architectural Patterns

### Pattern 1: Staging Table Import (CSV → Students)

**What:** Load CSV rows into a staging table keyed by `(import_id, row_no)`, validate, then merge into `students` with `ON CONFLICT (student_number) DO UPDATE`.
**When to use:** Every CSV import; enables idempotent retries and row-level error reporting.
**Trade-offs:** Extra table vs. simpler direct insert. Worth it for admin batch imports where partial failure must not corrupt production data.

**Example:**
```sql
-- Staging (per import batch)
CREATE TABLE students_staging (
  import_id   UUID NOT NULL,
  row_no      INT NOT NULL,
  student_number TEXT NOT NULL,
  full_name   TEXT,
  -- other CSV fields
  PRIMARY KEY (import_id, row_no)
);

-- Merge step (single transaction)
INSERT INTO students (student_number, full_name, ...)
SELECT student_number, full_name, ...
FROM students_staging
WHERE import_id = $1
ON CONFLICT (student_number) DO UPDATE SET
  full_name = EXCLUDED.full_name,
  updated_at = now();
```

### Pattern 2: Convention-Based File Linking (Scan → Links)

**What:** For each `(category_folder, filename_pattern)`, extract `student_number` from filename, verify student exists in DB, upsert `student_documents` with relative path and `found_at` timestamp.
**When to use:** v1 file discovery; replaces manual folder checks.
**Trade-offs:** Brittle if naming drifts — mitigate with strict validation logs and scan reports listing unmatched files.

**Example:**
```python
DOCUMENT_RULES = [
    {"type": "picture",     "dir": "Picture",     "pattern": r"^(?P<num>\d+)\.jpg$"},
    {"type": "academic",    "dir": "Academic",    "pattern": r"^AC(?P<num>\d+)\.pdf$"},
    {"type": "eca",         "dir": "ECA",         "pattern": r"^ECA(?P<num>\d+)\.pdf$"},
    {"type": "reference",   "dir": "Reference",   "pattern": r"^R(?P<num>\d+)\.pdf$"},
    {"type": "testimonial", "dir": "Testimonial", "pattern": r"^T(?P<num>\d+)\.pdf$"},
    {"type": "transcript",  "dir": "Transcript",  "pattern": r"^TR(?P<num>\d+)\.pdf$"},
]

# Upsert: UNIQUE (student_number, document_type_id)
# Store path relative to DATA_ROOT, not absolute host path
```

### Pattern 3: Completeness Matrix (Students × Types → Missing Flags)

**What:** Treat all six document types as required per student (v1). Compute status via cross join + left join, not by scanning disk at query time.
**When to use:** Admin reports, future Bento dashboard cells.
**Trade-offs:** Requires scan to have run; stale if files change on disk without rescan (acceptable for v1 batch model).

**Example:**
```sql
SELECT s.student_number,
       dt.code AS document_type,
       sd.file_path IS NOT NULL AS present,
       sd.file_path IS NULL AS missing
FROM students s
CROSS JOIN document_types dt
LEFT JOIN student_documents sd
  ON sd.student_number = s.student_number
 AND sd.document_type_id = dt.id
WHERE dt.required = true
ORDER BY s.student_number, dt.sort_order;
```

### Pattern 4: Single App Image, Multiple Entrypoints

**What:** One Docker image runs CLI (`python -m cli import`) or API (`uvicorn api.main:app`) via `command` override in Compose.
**When to use:** v1 CLI-first; avoids duplicating dependencies and domain code.
**Trade-offs:** Image slightly larger than CLI-only; still simpler than separate worker image until async queue is needed.

## Data Flow

### Batch Workflow (v1 primary path)

```
Admin drops CSV + files on host
         │
         ▼
┌────────────────────┐
│ docker compose up  │  db healthy → app available
│ -d db              │
└─────────┬──────────┘
          │
          ▼
┌────────────────────┐     staging table      ┌──────────────┐
│ cli import csv     │ ─────────────────────► │ students     │
│                    │     merge upsert       │ import_runs  │
└─────────┬──────────┘                        └──────────────┘
          │
          ▼
┌────────────────────┐   read volume mount    ┌──────────────┐
│ cli scan files     │ ─────────────────────► │ student_     │
│                    │   upsert links         │ documents    │
│                    │                        │ scan_runs    │
└─────────┬──────────┘                        └──────────────┘
          │
          ▼
┌────────────────────┐   SQL join (no FS)     ┌──────────────┐
│ cli report         │ ◄───────────────────── │ completeness │
│ missing-docs       │                        │ view/query   │
└────────────────────┘
```

### Request Flow (future API/UI)

```
Admin browser
    ↓ HTTP GET /students?missing=transcript
REST API handler
    ↓
Completeness repository (SQL)
    ↓
PostgreSQL (students JOIN document_types LEFT JOIN student_documents)
    ↓
JSON: [{ student_number, missing: ["transcript", "eca"] }, ...]
    ↓
Bento grid UI renders completeness cells
```

### Key Data Flows

1. **CSV import:** Host CSV file → parser validates columns → staging rows → transactional merge into `students` → `import_runs` records success/fail counts. Direction: **file → DB only**.
2. **File scan:** Scanner walks each category subfolder under `DATA_ROOT/Student/` → regex extracts student number → lookup student in DB → upsert link or log orphan/unmatched → `scan_runs` audit. Direction: **filesystem → DB** (read FS, write DB).
3. **Completeness report:** Query crosses all students with all required types → flags gaps. Direction: **DB → report** (no filesystem).
4. **Future document serve:** API resolves stored relative path → streams file from mounted volume with auth check. Direction: **DB path lookup → filesystem read → HTTP response**.

### State Management

No client-side state in v1. Server state lives in PostgreSQL:

| State | Stored in | Updated by |
|-------|-----------|------------|
| Student roster | `students` | CSV import |
| File links | `student_documents` | File scan |
| Last import metadata | `import_runs` | CSV import |
| Last scan metadata | `scan_runs` | File scan |
| Completeness | Derived view / query | Recomputed on read from links |

**Rescan behavior:** Scan is **idempotent** — re-running updates `file_path`, `file_size`, `scanned_at` for matched files; clears or marks stale links if files removed (explicit policy: set `present = false` or delete row — recommend soft `missing_since` column for audit trail).

## Suggested Build Order

Dependencies dictate phase sequencing for the roadmap:

| Order | Component | Depends on | Delivers |
|-------|-----------|------------|----------|
| **1** | Docker Compose + PostgreSQL + migrations | — | Runnable `db` service, empty schema, healthchecks |
| **2** | Document type catalog + core schema | (1) | `students`, `document_types`, `student_documents`, run audit tables |
| **3** | CSV import pipeline | (2) | Populated student registry from admin CSV |
| **4** | File scanner / linker | (2), (3) | Links files to existing students; logs orphans |
| **5** | Completeness engine + CLI report | (4) | Missing-document flags per student per category |
| **6** | CLI orchestration polish | (3–5) | Single documented workflow: import → scan → report |
| **7** | REST API (read-only) | (5) | JSON endpoints for students, documents, missing report |
| **8** | Web UI (Bento dashboard) | (7) | Admin visual completeness matrix |

**Why this order:**

1. **Schema before pipelines** — import and scan both need stable tables and the document type catalog.
2. **Students before scan** — scanner matches files to DB records; scanning first produces orphan noise without roster context (education DMS systems treat student ID as the join key between SIS/roster and documents).
3. **Scan before completeness** — missing flags are derived from `student_documents`, not live filesystem checks.
4. **CLI before API/UI** — validates domain logic with real `data/Student/` folders; UI becomes a thin layer over proven queries.
5. **API before UI** — enforces clean boundaries; Bento grid never touches PostgreSQL or filesystem directly.

**Parallelization note:** Steps (3) import and (4) scanner **code** can be developed in parallel after (2), but **integration testing** must run import before scan. Completeness (5) can start once scanner upsert logic is stubbed with fixture data.

## Scaling Considerations

| Scale | Architecture Adjustments |
|-------|--------------------------|
| **0–2k students (SPCS v1)** | Monolith app container + PostgreSQL; batch CLI; bind mount `data/Student/` |
| **2k–50k students** | Add indexes on `(student_number, document_type_id)`; optional materialized completeness view refreshed post-scan; scan per category folder in parallel threads |
| **50k+ / multi-school** | Object storage (S3) instead of bind mount; async scan workers (Redis/Celery); partition `students` by cohort/year; read replicas for reporting |

### Scaling Priorities

1. **First bottleneck:** Full directory scan latency on large `data/Student/` trees — fix with incremental scan (compare mtime/size), scan only changed folders, or parallelize per category.
2. **Second bottleneck:** Completeness report query cost — materialize `student_completeness` table updated at end of each scan run.

For SPCS internal single-school use, the v1 monolith comfortably covers expected scale. Do not add Redis/workers until scan duration exceeds admin tolerance (~minutes).

## Anti-Patterns

### Anti-Pattern 1: Filesystem as Source of Truth for Student Identity

**What people do:** Create student records by parsing filenames during scan.
**Why it's wrong:** CSV holds authoritative roster fields (name, class, DOB); filename-only records miss metadata and allow typos/orphan files to pollute the registry.
**Do this instead:** Import CSV first; scanner only links files to **existing** `student_number` rows; log unmatched files separately.

### Anti-Pattern 2: Storing File Bytes in PostgreSQL

**What people do:** `BYTEA` columns or large objects for PDFs/JPGs.
**Why it's wrong:** Bloats DB backups, slows scans, fights the existing folder structure already on disk.
**Do this instead:** Store relative path, file size, mtime, and document type in `student_documents`; read files from volume mount when serving.

### Anti-Pattern 3: Live Filesystem Queries for Completeness

**What people do:** Check `os.path.exists()` on every admin page load.
**Why it's wrong:** Slow, race-prone, breaks when API and files run on different containers without shared mount.
**Do this instead:** Batch scan writes link state to DB; completeness reads DB only; admin re-runs scan after file changes.

### Anti-Pattern 4: Monolithic "God Service" Container

**What people do:** PostgreSQL, app, and nginx in one container.
**Why it's wrong:** Violates Docker one-process guidance; complicates upgrades and healthchecks.
**Do this instead:** Separate `db` and `app` services; add `web` only when UI ships ([Docker best practices](https://docs.docker.com/build/building/best-practices/)).

### Anti-Pattern 5: Real-Time File Watchers in v1

**What people do:** inotify/FSEvents watching `data/Student/`.
**Why it's wrong:** Adds daemon complexity, Docker mount quirks, and duplicate events — out of scope per PROJECT.md.
**Do this instead:** Explicit `scan` command; document that admins run scan after dropping new files.

## Integration Points

### External Services

| Service | Integration Pattern | Notes |
|---------|---------------------|-------|
| **Host filesystem (`data/Student/`)** | Docker bind mount read-only in v1 | Path via `DATA_ROOT` env; store relative paths in DB |
| **PostgreSQL** | `DATABASE_URL`; init via migrations volume | Use `depends_on: condition: service_healthy` |
| **Future SIS (PowerSchool, etc.)** | CSV export or OneRoster CSV manifest | v1 uses custom CSV; design import mapping layer for future OneRoster compatibility |
| **Future object storage** | Replace bind mount with S3-compatible driver | Not v1; keep repository interface storage-agnostic |

### Internal Boundaries

| Boundary | Communication | Notes |
|----------|---------------|-------|
| Import ↔ Scanner | **None (DB only)** | No direct calls; import completes before scan in workflow |
| Scanner ↔ Completeness | **DB only** | Completeness never imports scanner module |
| CLI ↔ Services | **In-process function calls** | CLI is thin wrapper |
| API ↔ Services | **In-process (same app image)** | Reuse services; do not duplicate SQL in routes |
| Web ↔ API | **HTTP/JSON** | CORS + staff auth when added |

## Sources

- [Docker Compose: Control startup order](https://docs.docker.com/compose/how-tos/startup-order/) — healthcheck-gated `depends_on` (HIGH confidence, official)
- [Docker building best practices](https://docs.docker.com/build/building/best-practices/) — one concern per container (HIGH confidence, official)
- [Bulk insert staging pattern (PostgreSQL)](https://webdelo.com/blog/bulk-insert-postgresql-go) — CSV import architecture (MEDIUM confidence, practitioner)
- [TYPO3 FAL database structure](https://docs.typo3.org/m/typo3/reference-coreapi/10.4/en-us/ApiOverview/Fal/Architecture/Database.html) — file metadata separate from storage (HIGH confidence, official)
- [DocumentLOK (education DMS)](https://www.documentlok.com/) — student record completeness audits (MEDIUM confidence, vendor)
- [GEGI Folders Audit](https://gegi.freshdesk.com/support/solutions/articles/24000017935-folders-audit-tracking-the-required-student-documents) — missing document tracking UX (MEDIUM confidence, vendor docs)
- [DocuFlow (Docker doc pipeline reference)](https://github.com/Shashank0701-byte/docuflow) — hot-folder scan + PostgreSQL pattern (MEDIUM confidence, open source)
- [miha-taskflow layered architecture](https://github.com/MCMXCVIII-XXI/miha-taskflow) — CLI + API shared domain layers (MEDIUM confidence, open source)
- SPCS PROJECT.md — filename conventions, six folders, v1 scope constraints (HIGH confidence, project authoritative)

---
*Architecture research for: SPCS Student Transcript System*
*Researched: 2026-06-21*
