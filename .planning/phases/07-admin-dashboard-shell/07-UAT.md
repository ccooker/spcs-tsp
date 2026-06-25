---
status: testing
phase: 07-admin-dashboard-shell
source: [07-VERIFICATION.md]
started: 2026-06-24T17:40:00.000Z
updated: 2026-06-24T17:40:00.000Z
---

## Current Test

number: 1
name: Docker browser dashboard load
expected: |
  Run `docker compose up --build`, then open http://localhost:8000 in a desktop browser.
  React admin dashboard loads with left sidebar, Bento stat tiles, Needs attention table, and Recent activity panel — not a blank page or API JSON.
awaiting: user response

## Tests

### 1. Docker browser dashboard load
expected: `docker compose up --build`, open http://localhost:8000 — sidebar + Bento tiles + tables render; not blank page or raw JSON
result: [pending]

### 2. Live data rendering with seeded roster
expected: After import-and-scan populates roster, stat tiles show cohort values; preview table lists lowest-score students; activity cards show run metrics or never-run placeholders
result: [pending]

### 3. Desktop Bento layout and prohibitions
expected: Hero Complete % tile spans 2×2 with traffic-light colors; sidebar shows "SPCS Student Transcript System" and single active Dashboard item; no header refresh/import/scan buttons; table rows not clickable
result: [pending]

## Summary

total: 3
passed: 0
issues: 0
pending: 3
skipped: 0
blocked: 0

## Gaps
