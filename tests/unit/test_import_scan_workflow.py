"""Unit tests for ImportScanWorkflow orchestration policy (D-05, D-06, D-08)."""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import MagicMock

import pytest

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://spcs:changeme@localhost:5432/spcs")
os.environ.setdefault("DATA_ROOT", "/data/Student")

from spcs.services.document_scan import ScanResult
from spcs.services.mount_validator import MountValidationError, MountValidationResult
from spcs.services.student_import import ImportResult


def test_workflow_skips_scan_on_header_error() -> None:
    """Scan must not run when import reports header_error (D-05)."""
    import_svc = MagicMock()
    import_svc.run.return_value = ImportResult(
        import_id=1,
        source_filename="bad.csv",
        rejected=1,
        header_error=True,
    )
    scan_svc = MagicMock()

    from spcs.services.import_scan_workflow import ImportScanWorkflow

    result = ImportScanWorkflow(import_svc, scan_svc).run(Path("bad.csv"))

    assert result.scan_skipped is True
    assert result.scan_result is None
    assert result.import_failed is True
    scan_svc.run.assert_not_called()


def test_workflow_skips_scan_on_rejected_rows() -> None:
    """Scan must not run when import has rejected rows (D-05)."""
    import_svc = MagicMock()
    import_svc.run.return_value = ImportResult(
        import_id=1,
        source_filename="invalid.csv",
        rejected=2,
        header_error=False,
    )
    scan_svc = MagicMock()

    from spcs.services.import_scan_workflow import ImportScanWorkflow

    result = ImportScanWorkflow(import_svc, scan_svc).run(Path("invalid.csv"))

    assert result.scan_skipped is True
    assert result.scan_result is None
    assert result.import_failed is True
    scan_svc.run.assert_not_called()


def test_workflow_returns_scan_error_after_successful_import() -> None:
    """MountValidationError preserves committed import_result (D-06)."""
    import_svc = MagicMock()
    import_result = ImportResult(import_id=1, source_filename="valid.csv", accepted=2)
    import_svc.run.return_value = import_result
    scan_svc = MagicMock()
    scan_svc.run.side_effect = MountValidationError(
        MountValidationResult(success=False, errors=["DATA_ROOT missing"])
    )

    from spcs.services.import_scan_workflow import ImportScanWorkflow

    result = ImportScanWorkflow(import_svc, scan_svc).run(Path("valid.csv"))

    assert result.import_result is import_result
    assert result.scan_error == "DATA_ROOT missing"
    assert result.scan_result is None
    assert result.succeeded is False
    scan_svc.run.assert_called_once()


def test_workflow_success_path() -> None:
    """Both services run on clean import; scan_result populated (D-04)."""
    import_svc = MagicMock()
    import_result = ImportResult(import_id=1, source_filename="valid.csv", accepted=2)
    import_svc.run.return_value = import_result
    scan_result = ScanResult(scan_run_id=1, files_scanned=10, files_linked=5)
    scan_svc = MagicMock()
    scan_svc.run.return_value = scan_result

    from spcs.services.import_scan_workflow import ImportScanWorkflow

    result = ImportScanWorkflow(import_svc, scan_svc).run(Path("valid.csv"))

    import_svc.run.assert_called_once_with(Path("valid.csv"))
    scan_svc.run.assert_called_once()
    assert result.import_result is import_result
    assert result.scan_result is scan_result
    assert result.scan_skipped is False
    assert result.scan_error is None
    assert result.import_failed is False
    assert result.succeeded is True


def test_workflow_missing_file_warning_non_blocking() -> None:
    """missing_file_count > 0 does not block scan when import otherwise OK (D-08)."""
    import_svc = MagicMock()
    import_svc.run.return_value = ImportResult(
        import_id=1,
        source_filename="valid.csv",
        accepted=2,
        missing_file_count=3,
        rejected=0,
        header_error=False,
    )
    scan_result = ScanResult(scan_run_id=2, files_scanned=5, files_linked=2)
    scan_svc = MagicMock()
    scan_svc.run.return_value = scan_result

    from spcs.services.import_scan_workflow import ImportScanWorkflow

    result = ImportScanWorkflow(import_svc, scan_svc).run(Path("valid.csv"))

    assert result.import_failed is False
    assert result.scan_skipped is False
    assert result.scan_result is scan_result
    scan_svc.run.assert_called_once()
