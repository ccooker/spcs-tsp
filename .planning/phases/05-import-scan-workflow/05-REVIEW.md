---
phase: 05-import-scan-workflow
reviewed: 2026-06-23T12:00:00Z
depth: standard
files_reviewed: 5
files_reviewed_list:
  - src/spcs/services/import_scan_workflow.py
  - src/spcs/cli.py
  - README.md
  - tests/unit/test_import_scan_workflow.py
  - tests/integration/test_import_scan.py
findings:
  critical: 0
  warning: 2
  info: 1
  total: 3
status: issues_found
---

# Phase 5: Code Review Report

**Reviewed:** 2026-06-23T12:00:00Z
**Depth:** standard
**Files Reviewed:** 5
**Status:** issues_found

## Summary

Phase 5 delivers a thin, well-structured orchestration layer: `ImportScanWorkflow` correctly gates scan on import failure (D-05), preserves committed import results on mount validation failure (D-06), and treats missing-file warnings as non-blocking (D-08). The CLI command mirrors existing render/exit patterns and unit tests cover the core policy matrix.

Two robustness gaps remain. Non-mount scan failures escape the workflow before the CLI can render the import summary, which breaks the combo command's operational contract when import succeeded but scan did not. The handler also relies on a production `assert` for control flow instead of an explicit guard with `typer.Exit(code=1)`.

## Warnings

### WR-01: Non-mount scan failures skip import summary rendering

**File:** `src/spcs/services/import_scan_workflow.py:51-54`, `src/spcs/cli.py:131-133`
**Issue:** `ImportScanWorkflow.run()` only catches `MountValidationError`. Any other scan failure (`SQLAlchemyError`, `OSError` from `Path.stat()`, etc.) propagates out of `run()` before returning. The CLI calls `_render_summary()` only after `run()` completes, so a successful import followed by a non-mount scan failure shows a Python traceback with no import summary — even though the import is already committed (D-06). Admins cannot tell the import succeeded, unlike the mount-validation path handled per D-12.
**Fix:** Broaden workflow error capture so the CLI always gets a result object when import completes:

```python
# import_scan_workflow.py
        try:
            scan_result = self._scan.run()
        except MountValidationError as exc:
            return ImportScanResult(import_result=import_result, scan_error=str(exc))
        except Exception as exc:
            return ImportScanResult(import_result=import_result, scan_error=str(exc))
```

Alternatively, wrap the CLI handler so `_render_summary(result.import_result)` runs when import did not fail, even if scan raises.

### WR-02: Production `assert` used for CLI control flow

**File:** `src/spcs/cli.py:142`
**Issue:** `assert result.scan_result is not None` guards the success path. If workflow logic ever regresses, Python raises `AssertionError` (exit code 1 via traceback, not `typer.Exit`) and may omit `-O`-safe behavior. Other CLI commands in this module use explicit checks and `typer.Exit(code=1)`.
**Fix:** Replace the assert with an explicit guard:

```python
    if result.scan_result is None:
        console.print("[red]Internal error:[/red] scan succeeded flag set but no scan result.")
        raise typer.Exit(code=1)
    _render_scan_summary(result.scan_result)
```

## Info

### IN-01: README Phase 4 scope section omits `import-and-scan`

**File:** `README.md:123-129`
**Issue:** The admin workflow section correctly promotes `spcs import-and-scan` as the primary refresh path, but the closing "Phase 4 scope (v1 CLI)" bullet list still enumerates only `import students`, `scan documents`, and report commands. Readers scanning the footer may miss that the combo command is part of v1.
**Fix:** Add `` `spcs import-and-scan` `` to the Phase 4/v1 CLI bullet list, or rename the section to reflect v1/v2 scope and include the combo command.

---

_Reviewed: 2026-06-23T12:00:00Z_
_Reviewer: Claude (gsd-code-reviewer)_
_Depth: standard_
