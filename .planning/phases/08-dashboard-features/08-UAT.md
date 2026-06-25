---
status: diagnosed
phase: 08-dashboard-features
source: [08-VERIFICATION.md]
started: 2026-06-25T04:00:00.000Z
updated: 2026-06-25T12:10:00.000Z
---

## Current Test

[testing complete — fix applied, re-run UAT recommended]

## Tests

### 1. Matrix sticky columns while scrolling
expected: Load /matrix with many students; scroll horizontally and vertically. Identity columns (Student Number, Name, Class, Year) and header row remain visible while scrolling.
result: issue
reported: "page only show words: |SPCS Dashboard"
severity: blocker

### 2. Filtered CSV download end-to-end
expected: Apply a class filter; download CSV from Export page and filter-bar Export CSV button. Browser saves cohort-report-YYYY-MM-DD.csv with CLI columns matching filtered roster.
result: issue
reported: "only see SPCS Dashboard"
severity: blocker

## Summary

total: 2
passed: 0
issues: 2
pending: 0
skipped: 0
blocked: 0

## Gaps

- truth: "Dashboard and feature pages load the full React SPA with sidebar, filters, and content"
  status: failed
  reason: "User reported: page only show words: |SPCS Dashboard / only see SPCS Dashboard"
  severity: blocker
  test: 1
  root_cause: "tests/integration/test_api_frontend.py autouse fixture unconditionally copied tests/fixtures/web/dist/index.html stub over web/dist/index.html, replacing the Vite SPA shell (no script tags) while JS/CSS assets remained. Likely triggered by running integration tests inside the live Docker container."
  artifacts:
    - path: "tests/integration/test_api_frontend.py"
      issue: "_ensure_web_dist fixture always overwrites index.html with 153-byte stub"
    - path: "tests/fixtures/web/dist/index.html"
      issue: "Minimal stub body text 'SPCS Dashboard' — matches user-visible symptom exactly"
    - path: "web/dist/index.html"
      issue: "Was replaced with stub; real build includes script module and root div"
  missing:
    - "Guard fixture: only copy stub when web/dist/index.html does not exist"
    - "Rebuild Docker image to restore Vite index.html in running container"
  debug_session: ""

- truth: "Filtered CSV download saves cohort-report-YYYY-MM-DD.csv with CLI columns matching filtered roster"
  status: failed
  reason: "User reported: only see SPCS Dashboard"
  severity: blocker
  test: 2
  root_cause: "Same SPA shell overwrite as test 1 — CSV controls never rendered because React app did not boot"
  artifacts:
    - path: "tests/integration/test_api_frontend.py"
      issue: "Shared root cause with test 1"
  missing:
    - "Same fix as test 1; re-run UAT after dashboard loads"
  debug_session: ""
