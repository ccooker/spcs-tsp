---
status: testing
phase: 01-foundation
source: 01-01-SUMMARY.md, 01-02-SUMMARY.md, 01-03-SUMMARY.md, 01-04-SUMMARY.md
started: 2026-06-22T12:00:00.000Z
updated: 2026-06-22T12:00:00.000Z
---

## Current Test

number: 1
name: Cold Start Smoke Test
expected: |
  Kill any running containers (`docker compose down`). Ensure `.env` exists (copy from `.env.example` if needed). Start fresh with `docker compose up --build`. Both `db` and `app` services start: Postgres becomes healthy, app runs bootstrap (migrate → mount validate → audit), then stays running idle. No crash loops or immediate exit.
awaiting: user response

## Tests

### 1. Cold Start Smoke Test
expected: Fresh `docker compose up --build` starts db+app; bootstrap completes; app container stays running (no immediate exit)
result: [pending]

### 2. Database Connectivity
expected: `docker compose exec -T app uv run python -c "from spcs.db.session import engine; engine.connect()"` succeeds without error
result: [pending]

### 3. Document Mount Readable
expected: `docker compose exec -T app test -d /data/Student/Picture` exits 0; student document files visible under `/data/Student/` inside the container
result: [pending]

### 4. Schema and Document Types Seeded
expected: After bootstrap, Postgres has eight public tables and exactly six rows in `document_types` (Picture, Academic, ECA, Reference, Testimonial, Transcript)
result: [pending]

### 5. Startup Audit Events
expected: `audit_log` contains startup events after bootstrap — at minimum `startup.begin`, `migration.success`, `mount.validation`, and `startup.complete` (query via README psql command or integration test passes)
result: [pending]

### 6. Missing Subfolder Fails Fast
expected: If any of the six required subfolders under `data/Student/` is removed and stack restarted, app container exits with a clear mount error logged (audit_log `mount.error` or visible in `docker compose logs app`)
result: [pending]

### 7. Empty Subfolder Warns Only
expected: An empty (zero-file) subfolder produces a warning in logs but startup still completes and app container stays running
result: [pending]

## Summary

total: 7
passed: 0
issues: 0
pending: 7
skipped: 0
blocked: 0

## Gaps

[none yet]
