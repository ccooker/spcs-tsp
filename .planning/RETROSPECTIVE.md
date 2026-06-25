# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

## Milestone: v2.0 — Web Admin & API

**Shipped:** 2026-06-25
**Phases:** 4 | **Plans:** 16 | **Timeline:** 2026-06-23 → 2026-06-25 (2 days)

### What Was Built

- Single `spcs import-and-scan` CLI command with README OPS-01 restructure (combo refresh primary)
- FastAPI REST layer: paginated roster, per-student checklist, async import/scan/workflow with 202/poll
- React 19 + Vite 8 SPA with shadcn/ui Bento dashboard home, live cohort stats, and activity panel
- Completeness matrix, student search/filter with URL sync, detail drill-down, and CSV export
- Docker multi-stage build serving same-origin API + SPA on port 8000

### What Worked

- Building API before UI (Phases 6 → 7 → 8) let the dashboard consume real endpoints from day one
- Reusing CompletenessService and CLI-parity schemas avoided drift between CLI, API, and UI
- Wave-based phase plans with explicit dependencies kept 16 plans across 4 phases orderly
- Gap-closure plan (08-05) caught filter debounce and export sync bugs before ship

### What Was Inefficient

- No milestone audit before close — relied on phase verification and open artifact audit
- Phase 08 verification left browser-only checks (sticky columns, CSV download) as human_needed
- Phase 01 manual UAT still open from v1.0 — carried forward twice

### Patterns Established

- `begin/execute` service split with daemon threads for API async operations
- Same-origin `app.frontend()` after API routers — no CORS middleware
- URL-synced filter state with debounce guard (`localQ === debouncedQ` before URL write)
- React Query hooks with 404-as-empty for latest-run endpoints

### Key Lessons

1. API-first layering on a proven CLI backend accelerated UI without rewriting domain logic
2. Browser UX verification (sticky layout, file download) needs explicit UAT even when automated tests pass
3. Acknowledge deferred UAT at milestone close rather than blocking ship for internal admin tools

### Cost Observations

- Model profile: quality
- 16 plans across 4 phases in ~2 calendar days
- Notable: Phase 7 scaffold (Vite + shadcn) was largest single-plan file churn; Phase 8 had 5 plans for feature depth

---

## Milestone: v1.0 — MVP

**Shipped:** 2026-06-24
**Phases:** 4 | **Plans:** 13 | **Timeline:** 2026-06-21 → 2026-06-24 (3 days)

### What Was Built

- Docker Compose stack (PostgreSQL 17 + Python app) with mount validation and audit-ready bootstrap
- Full v1 schema with Alembic migrations, six document types, and JSONB audit_log
- CSV student import with validation, duplicate quarantine, COALESCE upsert, and Rich CLI summaries
- Document scan service linking files across six folders by naming convention with idempotent re-scan
- Completeness reporting: per-student checklist and cohort roster with filters
- Documented admin workflow in README (import → scan → report)

### What Worked

- Four-phase vertical slice (Foundation → Import → Linking → Completeness) kept dependencies clear
- Shared `filename_matcher` module avoided drift between import sanity checks and scan logic
- Integration tests against live Docker Postgres caught migration and path-resolution issues early
- Atomic task commits with TDD (test → feat) made rollback and review straightforward

### What Was Inefficient

- REQUIREMENTS.md checkboxes and traceability table were not updated after Phase 1 — stale at close
- Phase 01 manual UAT (7 scenarios) never completed; deferred to post-ship verification
- No milestone audit run before close — relied on phase-level verification only

### Patterns Established

- Bootstrap owns in-process Alembic upgrade with audit events on failure
- Audit lifecycle uses fresh SessionLocal after transaction commit (Pitfall 6)
- Stale link reconciliation via `resolve_document_path` existence check only
- CAST filter params to VARCHAR for psycopg NULL-safe optional SQL filters

### Key Lessons

1. Update REQUIREMENTS.md checkboxes when a phase completes — not just at milestone close
2. Run `/gsd-audit-milestone` before `/gsd-complete-milestone` to catch integration gaps
3. CLI-first MVP validated core value without UI/API complexity; good fit for internal admin tool

### Cost Observations

- Model profile: quality
- 13 plans across 4 phases in ~3 calendar days
- Notable: Phase 3 scan/linking had the highest integration test count (56 green in Docker)

---

## Cross-Milestone Trends

### Process Evolution

| Milestone | Sessions | Phases | Key Change |
|-----------|----------|--------|------------|
| v2.0 | — | 4 | API-first then React SPA on same-origin Docker port |
| v1.0 | — | 4 | CLI-first MVP with GSD 4-phase vertical slice |

### Cumulative Quality

| Milestone | Tests | Coverage | Zero-Dep Additions |
|-----------|-------|----------|-------------------|
| v2.0 | 95+ Docker + vitest | — | FastAPI, React 19, Vite 8, shadcn/ui |
| v1.0 | 56+ integration (Docker) | — | Python 3.12 + Typer stack |

### Top Lessons (Verified Across Milestones)

1. Vertical phase ordering (import before scan before report/API before UI) prevented rework
2. Shared modules for cross-cutting logic (matcher, paths, audit, CompletenessService) reduce phase-boundary bugs
3. Run milestone audit or acknowledge gaps explicitly before close — don't assume phase verification is enough
