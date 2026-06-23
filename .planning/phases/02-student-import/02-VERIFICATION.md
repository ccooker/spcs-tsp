---
phase: 02-student-import
verified: 2026-06-22T18:00:00Z
status: human_needed
score: 9/11 must-haves verified
behavior_unverified: 2
overrides_applied: 0
behavior_unverified_items:
  - truth: "import_runs and audit_log record import lifecycle events after transaction commit"
    test: "Run a successful import and a failed import (bad_date.csv); query audit_log WHERE details->>'import_id' matches the import_run ID"
    expected: "import.started always present; import.completed on success; import.failed on validation/header failure; events appear only after the import transaction commits"
    why_human: "No named pytest covers audit event persistence or post-commit ordering; spot-check confirmed event types exist but not full lifecycle under failure/success matrix"
  - truth: "Post-import warns with count of students having no matching files in any document folder (non-blocking per D-08)"
    test: "Run spcs import students on valid.csv inside Docker with DATA_ROOT mounted; observe CLI output"
    expected: "Yellow Rich warning line shows N imported student(s) have no matching files; import still exits 0"
    why_human: "count_students_without_files returns correct count at runtime (spot-check: missing_file_count=1) but no automated test asserts CLI warning rendering"
human_verification:
  - test: "Run `docker compose exec app uv run spcs import students tests/fixtures/csv/valid.csv` and confirm Rich summary tables render Accepted/Created/Updated/Rejected plus optional file warning"
    expected: "Summary table shows counts; if students lack on-disk files, yellow warning appears; exit code 0 on clean import"
    why_human: "Rich console formatting and operator UX cannot be verified by grep or unit tests"
  - test: "After a failed import, query `SELECT row_no, error_message FROM import_errors WHERE import_id = <id>` using the printed Import run ID"
    expected: "Row-level errors match CLI Row Errors table; import_id in CLI matches DB"
    why_human: "End-to-end operator workflow confirmation beyond automated integration assertions"
---

# Phase 2: Student Import Verification Report

**Phase Goal:** Administrators can import and update student rosters from CSV with reliable row-level validation
**Verified:** 2026-06-22T18:00:00Z
**Status:** human_needed
**Re-verification:** No — initial verification

> **MVP mode note:** ROADMAP marks this phase `mode: mvp`, but the phase goal is not in user-story format (`As a …, I want …, so that ….`). Individual plans (02-01/02/02/03) use user stories; verification proceeds against the stated ROADMAP goal and success criteria. Consider `/gsd mvp-phase 2` to align the ROADMAP goal with MVP conventions.

## Goal Achievement

### Observable Truths

| # | Truth | Status | Evidence |
|---|-------|--------|----------|
| 1 | Admin can import CSV with student number, name, class/year, DOB, gender, contact, enrollment dates (SC1) | ✓ VERIFIED | `StudentCsvRow` + `CANONICAL_HEADERS` (8 fields); `test_import_valid_csv` passes in Docker (accepted=2) |
| 2 | Rows missing required fields / invalid data rejected with row-level errors — never silently skipped (SC2) | ✓ VERIFIED | Pydantic validators in `student_csv.py`; `test_rejects_invalid_rows`, `test_missing_required_rejects_row`, `test_import_summary_and_errors` |
| 3 | Re-import upserts by student_number — create new, update existing (SC3) | ✓ VERIFIED | COALESCE upsert in `student_import.py:241-255`; `test_reimport_upserts` (created=0, updated=1, no duplicate PK) |
| 4 | Student numbers stored as normalized text preserving leading zeros (SC4) | ✓ VERIFIED | `normalize_student_number` zfill(6); `test_pad_to_six_digits`; integration asserts `011018` in DB |
| 5 | Import summary shows accepted/rejected/updated counts plus listable error details (SC5) | ✓ VERIFIED | `ImportResult` + `_render_summary` Rich tables; `test_import_summary_and_errors` queries `import_errors` by `import_id` |
| 6 | CSV with wrong headers fails before staging; expected vs actual headers shown | ✓ VERIFIED | `_read_csv` header gate (`student_import.py:308-312`); `test_header_mismatch_zero_rows` (zero staging adds); CLI header mismatch table |
| 7 | In-batch duplicate student_numbers quarantine every conflicting row | ✓ VERIFIED | `_detect_duplicate_errors` flags all members; `test_duplicate_rows_quarantine_all` (rows 2 and 3 both error, no upsert) |
| 8 | All-or-nothing: zero production writes when any validation/duplicate error (D-15) | ✓ VERIFIED | Upsert only when `errors` empty (`student_import.py:195-216`); unit tests assert `session.execute.assert_not_called()`; integration asserts unchanged student count |
| 9 | Blank optional fields on re-import preserve existing DB values (D-14) | ✓ VERIFIED | `func.coalesce(excluded, existing)` upsert; `test_reimport_blank_keeps_existing` (class_name/year unchanged) |
| 10 | import_runs and audit_log record import lifecycle events after transaction commit | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED | `_log_import_event` + fresh `SessionLocal` after commit; Docker spot-check: `import.started` + `import.completed` on success, `import.failed` on bad_date — no named pytest |
| 11 | Post-import file sanity warning for students without on-disk files (D-08, non-blocking) | ⚠️ PRESENT_BEHAVIOR_UNVERIFIED | `count_students_without_files` + CLI yellow warning (`cli.py:53-57`); spot-check returned `missing_file_count=1` — no test asserts CLI output |

**Score:** 9/11 truths verified (2 present, behavior-unverified)

### Deferred Items

None — all gaps are in-scope for Phase 2; no later phase covers missing import functionality.

### Required Artifacts

| Artifact | Expected | Status | Details |
| -------- | ----------- | ------ | ------- |
| `src/spcs/services/student_number.py` | 6-digit normalization (D-05–D-07) | ✓ VERIFIED | 21 lines; exports `normalize_student_number`; wired via `StudentCsvRow` validator |
| `src/spcs/schemas/student_csv.py` | Canonical headers + row validation | ✓ VERIFIED | 94 lines; ISO date, placeholder, DOB validators; wired in import service |
| `data/templates/students_import_template.csv` | Admin template (D-03) | ✓ VERIFIED | Headers byte-match `CANONICAL_HEADERS`; example row `011018` |
| `src/spcs/services/student_import.py` | Full import pipeline | ✓ VERIFIED | 408 lines; header gate, staging, validation, duplicate detection, COALESCE upsert, audit, file sanity |
| `src/spcs/cli.py` | `spcs import students` command | ✓ VERIFIED | Typer command delegates to `StudentImportService`; Rich summary + error tables |
| `tests/fixtures/csv/*.csv` | 8 validation fixtures | ✓ VERIFIED | valid, bad_header, bad_date, duplicate, placeholder, missing_required, reimport_update, reimport_blank |
| `tests/unit/test_student_import_service.py` | Validation pipeline unit tests | ✓ VERIFIED | 4 tests covering invalid rows, header mismatch, duplicates, missing required |
| `tests/integration/test_student_import.py` | E2E import tests | ✓ VERIFIED | 4 integration tests; all pass in Docker |

### Key Link Verification

| From | To | Via | Status | Details |
| ---- | --- | --- | ------ | ------- |
| `cli.py` | `student_import.py` | `StudentImportService.run()` | ✓ WIRED | `import_students` → `service.run(file)` |
| `student_import.py` | `student_csv.py` | `StudentCsvRow.model_validate` | ✓ WIRED | Per-row validation in `_run` loop |
| `student_csv.py` | `student_number.py` | `normalize_student_number` validator | ✓ WIRED | `@field_validator("student_number")` |
| `student_import.py` | `import_errors.py` | ImportError ORM inserts | ✓ WIRED | `ImportErrorRow` on validation/header/duplicate failures |
| `student_import.py` | `students.py` | Conditional upsert (D-15) | ✓ WIRED | Upsert skipped when `errors` non-empty |
| `cli.py` | `import_errors` table | import_id for error lookup | ✓ WIRED | CLI prints Import run ID; integration queries by ID |
| `student_import.py` | `students.py` | COALESCE upsert (D-14) | ✓ WIRED | `func.coalesce(getattr(stmt.excluded, c.name), …)` — gsd-tools pattern miss; code confirmed |
| `student_import.py` | `audit.py` | Post-commit `log_event` | ✓ WIRED | `_log_import_event` with fresh session; events `import.started/completed/failed` |
| `student_import.py` | `DEFAULT_FOLDERS` | Post-import file probe (D-08) | ✓ WIRED | `count_students_without_files` uses `MountValidator.DEFAULT_FOLDERS` |

### Data-Flow Trace (Level 4)

| Artifact | Data Variable | Source | Produces Real Data | Status |
| -------- | ------------- | ------ | ------------------ | ------ |
| `StudentImportService._run` | `validated` rows | CSV → staging → `StudentCsvRow.model_validate` | Yes — from fixture/CSV content | ✓ FLOWING |
| `_render_summary` | `ImportResult` counts | Service return after DB upsert/query | Yes — created/updated from existing-ID query | ✓ FLOWING |
| CLI error table | `result.errors` | `ImportErrorRow` tuples from failed validation | Yes — persisted and returned in `ImportResult` | ✓ FLOWING |
| File sanity warning | `missing_file_count` | `count_students_without_files(data_root, student_numbers)` | Yes — filesystem probe under `Settings.data_root` | ✓ FLOWING |

### Behavioral Spot-Checks

| Behavior | Command | Result | Status |
| -------- | ------- | ------ | ------ |
| Unit test suite (20 tests) | `docker compose exec app uv run pytest tests/unit/test_student_number.py tests/unit/test_student_csv_schema.py tests/unit/test_student_import_service.py -q` | 20 passed | ✓ PASS |
| Integration suite (4 tests) | `docker compose exec app uv run pytest tests/integration/test_student_import.py -m integration -q` | 4 passed | ✓ PASS |
| Audit events on success | Python spot-check after `valid.csv` import | `['import.completed', 'import.started']` | ✓ PASS |
| Audit events on failure | Python spot-check after `bad_date.csv` import | `['import.failed', 'import.started']`, rejected=2 | ✓ PASS |
| Normalization invariant | `test_pad_to_six_digits` (via unit suite) | `"11018" → "011018"` | ✓ PASS |
| CLI console script registered | `pyproject.toml [project.scripts] spcs = "spcs.cli:app"` | Entry present | ✓ PASS |

### Probe Execution

Step 7c: SKIPPED — no probe scripts declared in PLAN/SUMMARY; not a migration/tooling phase.

### Requirements Coverage

| Requirement | Source Plan | Description | Status | Evidence |
| ----------- | ---------- | ----------- | ------ | -------- |
| STUD-01 | 02-01, 02-03 | Import students from CSV with all profile fields | ✓ SATISFIED | CLI + `StudentCsvRow` + `test_import_valid_csv` |
| STUD-02 | 02-02 | Row-level validation; invalid rows not silently skipped | ✓ SATISFIED | Validators + duplicate quarantine + all-or-nothing; unit/integration tests |
| STUD-03 | 02-03 | Upsert by student_number on re-import | ✓ SATISFIED | COALESCE upsert + `test_reimport_upserts` / `test_reimport_blank_keeps_existing` |
| STUD-04 | 02-01 | Text normalization preserving leading zeros | ✓ SATISFIED | `normalize_student_number` + schema validator + integration DB check |
| STUD-05 | 02-02, 02-03 | Summary counts + listable error details | ✓ SATISFIED | Rich summary (Accepted/Created/Updated/Rejected); `import_errors` queryable by `import_id`; CLI row error table |

All five Phase 2 requirement IDs appear in PLAN frontmatter and are accounted for. No orphaned STUD-* IDs for Phase 2.

### Anti-Patterns Found

| File | Line | Pattern | Severity | Impact |
| ---- | ---- | ------- | -------- | ------ |
| — | — | None in phase-modified source files | — | No TBD/FIXME/XXX; no stub handlers or empty API returns |

### Human Verification Required

### 1. Audit lifecycle post-commit ordering

**Test:** Import `valid.csv` then query `audit_log` for the printed import_id; repeat with `bad_date.csv`.
**Expected:** `import.started` on every run; `import.completed` on success; `import.failed` on validation failure; student rows unchanged on failure.
**Why human:** Spot-check confirmed event types; no pytest asserts audit persistence or commit ordering invariant.

### 2. File sanity CLI warning (D-08)

**Test:** Run import inside Docker with DATA_ROOT mounted; observe stdout when imported students lack matching files.
**Expected:** Non-blocking yellow warning with count; exit code 0 on otherwise successful import.
**Why human:** Runtime count verified; CLI Rich warning formatting not covered by automated tests.

### 3. Operator Rich summary UX

**Test:** Run `docker compose exec app uv run spcs import students tests/fixtures/csv/bad_date.csv`.
**Expected:** Summary shows Accepted=0, Rejected=N, Updated=0; Row Errors table lists row numbers and messages; exit code 1.
**Why human:** Visual/console output quality requires human confirmation.

### Gaps Summary

No blocking implementation gaps. The import pipeline is fully implemented and wired: header gate, row validation, duplicate quarantine, all-or-nothing commit, COALESCE upsert, persistent `import_errors`, Rich CLI summary, audit events, and file sanity probe all exist in code and pass 24 automated tests in Docker.

Two plan must-haves rely on runtime behavior (audit lifecycle ordering, CLI file warning display) without dedicated named tests — routed to human verification. Overall status is `human_needed`, not `gaps_found`.

---

_Verified: 2026-06-22T18:00:00Z_
_Verifier: Claude (gsd-verifier)_
