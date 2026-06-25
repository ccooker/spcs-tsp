---
status: testing
phase: 08-dashboard-features
source: [08-VERIFICATION.md]
started: 2026-06-25T04:00:00.000Z
updated: 2026-06-25T04:00:00.000Z
---

## Current Test

number: 1
name: Matrix sticky columns while scrolling
expected: |
  Load /matrix with many students; scroll horizontally and vertically.
  Identity columns (Student Number, Name, Class, Year) and header row remain visible while scrolling.
awaiting: user response

## Tests

### 1. Matrix sticky columns while scrolling
expected: Load /matrix with many students; scroll horizontally and vertically. Identity columns (Student Number, Name, Class, Year) and header row remain visible while scrolling.
result: [pending]

### 2. Filtered CSV download end-to-end
expected: Apply a class filter; download CSV from Export page and filter-bar Export CSV button. Browser saves cohort-report-YYYY-MM-DD.csv with CLI columns matching filtered roster.
result: [pending]

## Summary

total: 2
passed: 0
issues: 0
pending: 2
skipped: 0
blocked: 0

## Gaps
