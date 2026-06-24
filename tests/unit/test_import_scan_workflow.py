"""Unit tests for ImportScanWorkflow orchestration policy (D-05, D-06, D-08)."""

from __future__ import annotations

import os
from pathlib import Path
from unittest.mock import MagicMock, patch

import pytest

os.environ.setdefault("DATABASE_URL", "postgresql+psycopg://spcs:changeme@localhost:5432/spcs")
os.environ.setdefault("DATA_ROOT", "/data/Student")

from spcs.services.document_scan import ScanAlreadyRunningError, ScanResult
from spcs.services.mount_validator import MountValidationError, MountValidationResult
from spcs.services.student_import import ImportResult


def _mock_services(
    import_result: ImportResult,
    *,
    scan_result: ScanResult | None = None,
    scan_error: Exception | None = None,
) -> tuple[MagicMock, MagicMock]:
    import_svc = MagicMock()
    import_svc.begin_import_run.return_value = import_result.import_id
    import_svc.execute_import.return_value = import_result
    scan_svc = MagicMock()
    scan_svc.begin_scan_run.return_value = scan_result.scan_run_id if scan_result else 2
    if scan_error is not None:
        scan_svc.execute_scan.side_effect = scan_error
    elif scan_result is not None:
        scan_svc.execute_scan.return_value = scan_result
    return import_svc, scan_svc


@patch("spcs.services.import_scan_workflow._mark_scan_run_skipped")
def test_workflow_skips_scan_on_header_error(mock_mark_skipped: MagicMock) -> None:
    """Scan must not run when import reports header_error (D-05)."""
    import_svc, scan_svc = _mock_services(
        ImportResult(
            import_id=1,
            source_filename="bad.csv",
            rejected=1,
            header_error=True,
        )
    )

    from spcs.services.import_scan_workflow import ImportScanWorkflow

    result = ImportScanWorkflow(import_svc, scan_svc).run(Path("bad.csv"))

    assert result.scan_skipped is True
    assert result.scan_result is None
    assert result.import_failed is True
    scan_svc.execute_scan.assert_not_called()
    mock_mark_skipped.assert_called_once_with(2)


@patch("spcs.services.import_scan_workflow._mark_scan_run_skipped")
def test_workflow_skips_scan_on_rejected_rows(mock_mark_skipped: MagicMock) -> None:
    """Scan must not run when import has rejected rows (D-05)."""
    import_svc, scan_svc = _mock_services(
        ImportResult(
            import_id=1,
            source_filename="invalid.csv",
            rejected=2,
            header_error=False,
        )
    )

    from spcs.services.import_scan_workflow import ImportScanWorkflow

    result = ImportScanWorkflow(import_svc, scan_svc).run(Path("invalid.csv"))

    assert result.scan_skipped is True
    assert result.scan_result is None
    assert result.import_failed is True
    scan_svc.execute_scan.assert_not_called()
    mock_mark_skipped.assert_called_once_with(2)


def test_workflow_returns_scan_error_after_successful_import() -> None:
    """MountValidationError preserves committed import_result (D-06)."""
    import_result = ImportResult(import_id=1, source_filename="valid.csv", accepted=2)
    import_svc, scan_svc = _mock_services(
        import_result,
        scan_error=MountValidationError(
            MountValidationResult(success=False, errors=["DATA_ROOT missing"])
        ),
    )

    from spcs.services.import_scan_workflow import ImportScanWorkflow

    result = ImportScanWorkflow(import_svc, scan_svc).run(Path("valid.csv"))

    assert result.import_result is import_result
    assert result.scan_error == "DATA_ROOT missing"
    assert result.scan_result is None
    assert result.succeeded is False
    scan_svc.execute_scan.assert_called_once_with(2)


def test_workflow_success_path() -> None:
    """Both services run on clean import; scan_result populated (D-04)."""
    import_result = ImportResult(import_id=1, source_filename="valid.csv", accepted=2)
    scan_result = ScanResult(scan_run_id=2, files_scanned=10, files_linked=5)
    import_svc, scan_svc = _mock_services(import_result, scan_result=scan_result)

    from spcs.services.import_scan_workflow import ImportScanWorkflow

    csv_path = Path("valid.csv")
    result = ImportScanWorkflow(import_svc, scan_svc).run(csv_path)

    import_svc.begin_import_run.assert_called_once_with(csv_path)
    import_svc.execute_import.assert_called_once_with(1, csv_path)
    scan_svc.begin_scan_run.assert_called_once_with()
    scan_svc.execute_scan.assert_called_once_with(2)
    assert result.import_result is import_result
    assert result.scan_result is scan_result
    assert result.scan_skipped is False
    assert result.scan_error is None
    assert result.import_failed is False
    assert result.succeeded is True


def test_workflow_missing_file_warning_non_blocking() -> None:
    """missing_file_count > 0 does not block scan when import otherwise OK (D-08)."""
    import_result = ImportResult(
        import_id=1,
        source_filename="valid.csv",
        accepted=2,
        missing_file_count=3,
        rejected=0,
        header_error=False,
    )
    scan_result = ScanResult(scan_run_id=2, files_scanned=5, files_linked=2)
    import_svc, scan_svc = _mock_services(import_result, scan_result=scan_result)

    from spcs.services.import_scan_workflow import ImportScanWorkflow

    result = ImportScanWorkflow(import_svc, scan_svc).run(Path("valid.csv"))

    assert result.import_failed is False
    assert result.scan_skipped is False
    assert result.scan_result is scan_result
    scan_svc.execute_scan.assert_called_once()


def test_begin_workflow_propagates_scan_mutex_without_import() -> None:
    """Scan mutex failure must not create import_runs row (D-08)."""
    import_svc = MagicMock()
    scan_svc = MagicMock()
    scan_svc.begin_scan_run.side_effect = ScanAlreadyRunningError()

    from spcs.services.import_scan_workflow import ImportScanWorkflow

    workflow = ImportScanWorkflow(import_svc, scan_svc)
    with pytest.raises(ScanAlreadyRunningError):
        workflow.begin_workflow(Path("valid.csv"))

    import_svc.begin_import_run.assert_not_called()
