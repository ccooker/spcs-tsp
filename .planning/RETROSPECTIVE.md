# Project Retrospective

*A living document updated after each milestone. Lessons feed forward into future planning.*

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
| v1.0 | — | 4 | CLI-first MVP with GSD 4-phase vertical slice |

### Cumulative Quality

| Milestone | Tests | Coverage | Zero-Dep Additions |
|-----------|-------|----------|-------------------|
| v1.0 | 56+ integration (Docker) | — | Python 3.12 + Typer stack |

### Top Lessons (Verified Across Milestones)

1. Vertical phase ordering (import before scan before report) prevented rework
2. Shared modules for cross-cutting logic (matcher, paths, audit) reduce phase-boundary bugs
