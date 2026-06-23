---
status: testing
phase: 02-student-import
source: [02-VERIFICATION.md]
started: 2026-06-23T00:00:00.000Z
updated: 2026-06-23T00:00:00.000Z
---

## Current Test

number: 1
name: Audit lifecycle post-commit ordering
expected: |
  Import valid.csv then query audit_log for the printed import_id; repeat with bad_date.csv.
  import.started on every run; import.completed on success; import.failed on validation failure; student rows unchanged on failure.
awaiting: user response

## Tests

### 1. Audit lifecycle post-commit ordering
expected: import.started always present; import.completed on success; import.failed on validation/header failure; events appear only after the import transaction commits
result: [pending]

### 2. File sanity CLI warning (D-08)
expected: Yellow Rich warning line shows N imported student(s) have no matching files; import still exits 0 on otherwise successful import
result: [pending]

### 3. Operator Rich summary UX
expected: Failed import shows Accepted=0, Rejected=N, Updated=0; Row Errors table lists row numbers and messages; exit code 1
result: [pending]

### 4. Successful import Rich summary
expected: Summary table shows Accepted/Created/Updated/Rejected counts; optional file warning if students lack on-disk files; exit code 0 on clean import
result: [pending]

### 5. Import errors queryable by import_id
expected: After a failed import, row-level errors in import_errors match CLI Row Errors table; import_id in CLI matches DB
result: [pending]

## Summary

total: 5
passed: 0
issues: 0
pending: 5
skipped: 0
blocked: 0

## Gaps

[none yet]
