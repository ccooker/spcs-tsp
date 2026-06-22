# Phase 2: Student Import - Discussion Log

> **Audit trail only.** Do not use as input to planning, research, or execution agents.
> Decisions are captured in CONTEXT.md — this log preserves the alternatives considered.

**Date:** 2026-06-22
**Phase:** 2-Student Import
**Areas discussed:** CSV column mapping, Student number normalization, Row validation rules, Duplicates & re-import upsert

---

## CSV Column Mapping

| Option | Description | Selected |
|--------|-------------|----------|
| Strict template | Ship one canonical header row; import fails fast if headers don't match exactly | ✓ |
| Built-in aliases | Accept common SIS variants without config file | |
| YAML mapping file | Admin provides csv_mapping.yaml for their SIS export | |

**User's choice:** Strict template headers
**Notes:** Two separate columns for class_name and year. Ship `data/templates/students_import_template.csv`. Fail before any rows on header mismatch.

---

## Student Number Normalization

| Option | Description | Selected |
|--------|-------------|----------|
| Pad to 6 digits | Left-pad numeric IDs to 6 chars | ✓ |
| Preserve as-is | Store exactly what CSV contains | |
| Reject if wrong length | Require exact N-digit format | |

**User's choice:** Pad to 6 digits; digits only; reject >6 digits; warn if no matching files post-import
**Notes:** Strip whitespace; reject letters/special chars. Non-blocking sanity check counts students with zero file matches after import.

---

## Row Validation Rules

| Option | Description | Selected |
|--------|-------------|----------|
| student_number + full_name required | Other fields optional | ✓ |
| student_number only | Minimal roster import | |
| All 8 fields required | Strict validation | |

**User's choice:** student_number + full_name required; ISO 8601 dates only; placeholders → NULL; reject future DOB
**Notes:** N/A, NA, -, empty → NULL in optional fields. enrollment_date may be future.

---

## Duplicates & Re-Import Upsert

| Option | Description | Selected |
|--------|-------------|----------|
| Quarantine all duplicates | Flag every row sharing a student_number | ✓ |
| Last row wins | Keep final occurrence | |
| First row wins | Keep first occurrence | |

**User's choice:** Quarantine all duplicates; blank keeps existing on re-import; all-or-nothing commit; CLI table + DB errors
**Notes:** User confirmed all-or-nothing despite STUD-02/05 partial-import implication — resolved as validate-all-in-staging-first, commit zero students if any row fails, still report row-level errors. Blank optional fields don't overwrite existing DB values.

---

## Claude's Discretion

- Typer command naming and flags
- Staging pipeline batch size and COPY strategy
- BOM/UTF-8 handling
- Import audit event types
- Test fixture scope

## Deferred Ideas

- Microsoft credential login with admin-only import access (v2 RBAC — ENH-04)
