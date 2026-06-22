# Phase 1: Foundation - Context

**Gathered:** 2026-06-21
**Status:** Ready for planning

<domain>
## Phase Boundary

Administrators have a runnable Docker environment with validated file mounts and a database schema ready for student records and document linking. Phase 1 delivers INFR-01 through INFR-04 and OPS-02 — no CSV import, file scanning, or completeness reporting yet.

</domain>

<decisions>
## Implementation Decisions

### Mount Validation
- **D-01:** Startup **fails** if any of the six required subfolders is missing (Picture, Academic, ECA, Reference, Testimonial, Transcript).
- **D-02:** An empty subfolder (zero files) **warns but does not fail** startup — catches misconfiguration without blocking initial setup when data is still arriving.
- **D-03:** Scan depth is **configurable per folder** — recursive walk for Picture (nested Archive/year subfolders exist today); flat (direct children only) for the other five folders.
- **D-04:** `FileNotExist.txt` placeholder files **warn in logs** but do not fail startup or count as real documents.
- **D-05:** Mount validation runs at **startup and before each scan command** (scan re-validation implemented in Phase 3; schema/config hooks prepared in Phase 1).

### Schema Breadth
- **D-06:** Create the **full schema upfront** in Phase 1 — all tables for later phases (students, document_types, student_documents, scan_runs, import staging/errors, audit_log) exist but remain empty until populated.
- **D-07:** Seed the six document types (with filename patterns) via an **Alembic data migration** — every environment gets identical types.
- **D-08:** `student_number` is the **TEXT primary key** on students — preserves leading zeros for filename matching.
- **D-09:** `student_documents` stores a single **`relative_path` TEXT** column — path from `Student/` root (e.g., `Picture/110018.JPG`); resolved at runtime via `DATA_ROOT`.

### Container Startup Workflow
- **D-10:** **Auto-migrate on startup** — entrypoint runs `alembic upgrade head` before mount validation; idempotent.
- **D-11:** App container is **long-running** after startup checks — stays alive for `docker compose exec app <command>` in later phases.
- **D-12:** Phase 1 keep-alive is **idle wait** (`tail -f /dev/null` or equivalent) — no HTTP server until API phase.
- **D-13:** App waits for PostgreSQL via **`depends_on` with healthcheck** (`pg_isready`) before running migrations.

### Windows Dev Experience
- **D-14:** Bind mount uses **relative path in compose** — `./data/Student:/data/Student:ro` from repo root; works with Docker Desktop on Windows.
- **D-15:** Container `DATA_ROOT=/data/Student` — DB paths are relative to this root (no `Student/` prefix in stored paths).
- **D-16:** Commit **`.env.example`** with `DATABASE_URL`, `DATA_ROOT`, `POSTGRES_*` vars; devs copy to `.env`.
- **D-17:** Document in README that **Docker Desktop with WSL2 backend** is required for reliable bind mounts on Windows.

### audit_log Scope
- **D-18:** Phase 1 creates schema **and writes startup events** — container startup, migration runs, mount validation results.
- **D-19:** Records use **structured JSONB details** — columns include event_type, timestamp, actor, details JSONB payload.
- **D-20:** Phase 1 events use **`actor='system'`** — CLI user identity deferred to Phase 4.
- **D-21:** **Log failures too** — mount validation failures and migration errors written to audit_log before container exit.

### Claude's Discretion
- Exact Alembic migration file naming and table column types beyond the decisions above (indexes, constraints, nullable fields on deferred-use columns).
- Entrypoint shell script implementation details.
- Specific warning log message format for empty folders and FileNotExist.txt detection.
- pytest/testcontainers setup scope for Phase 1 (minimal smoke test vs. defer to plan phase).

</decisions>

<canonical_refs>
## Canonical References

**Downstream agents MUST read these before planning or implementing.**

### Requirements & Roadmap
- `.planning/REQUIREMENTS.md` — INFR-01 through INFR-04, OPS-02 requirement definitions
- `.planning/ROADMAP.md` — Phase 1 goal, success criteria, and dependency chain
- `.planning/PROJECT.md` — Core value, filename conventions, constraints, out-of-scope boundaries

### Research (stack, architecture, pitfalls)
- `.planning/research/SUMMARY.md` — Consolidated research findings and phase implications
- `.planning/research/STACK.md` — Python 3.12, Typer, SQLAlchemy, Alembic, PostgreSQL 17, Docker Compose version matrix
- `.planning/research/ARCHITECTURE.md` — Layered monolith structure, component boundaries, Docker service layout
- `.planning/research/PITFALLS.md` — Empty Docker mounts, relative paths, leading-zero normalization, idempotency patterns

### Live Data Layout
- `data/Student/` — Six subfolders with real student files (~10k); Picture has nested Archive/year subfolders and mixed-case extensions (.JPG/.jpg)

</canonical_refs>

<code_context>
## Existing Code Insights

### Reusable Assets
- None — greenfield application codebase. GSD/Cursor tooling exists; no Python app, Docker, or migration code yet.

### Established Patterns
- **Research stack locked:** Python 3.12 + uv, Typer CLI, SQLAlchemy 2.0 + Alembic + psycopg 3, PostgreSQL 17 (`postgres:17-bookworm`), Docker Compose v2.
- **Data-on-disk pattern:** Files stay on filesystem; DB stores metadata and relative paths only.
- **Real data conventions observed:** Picture files like `110018.JPG` (6-digit numbers, mixed case); nested subfolders under Picture only; `FileNotExist.txt` placeholders in several PDF folders.

### Integration Points
- Phase 2 (Import) connects to `students` table and import staging/error tables created here.
- Phase 3 (Scan) connects to `student_documents`, `scan_runs`, and mount validation hooks configured here.
- Phase 4 (Completeness) derives flags from schema relationships established here.
- Future API (v2) reuses same app container image and SQLAlchemy models.

</code_context>

<specifics>
## Specific Ideas

- Picture folder organization is non-flat (Archive, year-named subfolders) — recursive scan for Picture only reflects actual school data layout.
- Empty-folder tolerance supports gradual data population without blocking stack bring-up.
- Startup audit trail prioritizes troubleshooting mount/migration failures on Windows Docker Desktop.

</specifics>

<deferred>
## Deferred Ideas

None — discussion stayed within phase scope.

</deferred>

---

*Phase: 1-Foundation*
*Context gathered: 2026-06-21*
