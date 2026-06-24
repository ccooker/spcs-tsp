"""Shared import-then-scan orchestrator for CLI and API entrypoints (ENH-01, D-04)."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from pathlib import Path

from spcs.db.session import SessionLocal
from spcs.models.scan_runs import ScanRun
from spcs.services.document_scan import (
    DocumentScanService,
    ScanResult,
    _mark_scan_run_failed,
)
from spcs.services.mount_validator import MountValidationError
from spcs.services.student_import import ImportResult, StudentImportService


@dataclass
class WorkflowBeginResult:
    """Run IDs reserved before background workflow execution (D-07)."""

    import_run_id: int
    scan_run_id: int | None
    scan_skipped: bool = False


@dataclass
class ImportScanResult:
    """Outcome of a combined CSV import and document scan workflow."""

    import_result: ImportResult
    scan_result: ScanResult | None = None
    scan_skipped: bool = False
    scan_error: str | None = None

    @property
    def import_failed(self) -> bool:
        """True when import rejected rows or had a header error (matches cli.py gate)."""
        return self.import_result.rejected > 0 or self.import_result.header_error

    @property
    def succeeded(self) -> bool:
        """True only when import succeeded and scan completed."""
        return not self.import_failed and self.scan_result is not None


class ImportScanWorkflow:
    """Orchestrates CSV import followed by document scan (ENH-01)."""

    def __init__(
        self,
        import_service: StudentImportService | None = None,
        scan_service: DocumentScanService | None = None,
    ) -> None:
        self._import = import_service or StudentImportService()
        self._scan = scan_service or DocumentScanService()

    def run(self, csv_path: Path) -> ImportScanResult:
        """Import students from CSV, then scan document folders when import succeeds."""
        begin = self.begin_workflow(csv_path)
        return self.execute_workflow(
            begin.import_run_id, begin.scan_run_id, csv_path
        )

    def begin_workflow(self, csv_path: Path) -> WorkflowBeginResult:
        """Reserve scan and import run IDs for async 202 handoff (D-07, D-08)."""
        scan_run_id = self._scan.begin_scan_run()
        import_run_id = self._import.begin_import_run(csv_path)
        return WorkflowBeginResult(
            import_run_id=import_run_id,
            scan_run_id=scan_run_id,
        )

    def execute_workflow(
        self,
        import_run_id: int,
        scan_run_id: int | None,
        csv_path: Path,
    ) -> ImportScanResult:
        """Run import then scan in background thread context (D-05, D-06)."""
        import_result = self._import.execute_import(import_run_id, csv_path)

        if import_result.rejected > 0 or import_result.header_error:
            if scan_run_id is not None:
                _mark_scan_run_skipped(scan_run_id)
            return ImportScanResult(import_result=import_result, scan_skipped=True)

        try:
            scan_result = self._scan.execute_scan(scan_run_id)
        except MountValidationError as exc:
            if scan_run_id is not None:
                _mark_scan_run_failed(scan_run_id)
            return ImportScanResult(import_result=import_result, scan_error=str(exc))

        return ImportScanResult(import_result=import_result, scan_result=scan_result)


def _mark_scan_run_skipped(scan_run_id: int) -> None:
    """Mark pre-allocated scan run as skipped when import fails (Phase 5 D-05)."""
    session = SessionLocal()
    try:
        scan_run = session.get(ScanRun, scan_run_id)
        if scan_run is not None:
            scan_run.status = "skipped"
            scan_run.completed_at = datetime.now(UTC)
            session.commit()
    finally:
        session.close()
