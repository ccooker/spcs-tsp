"""Shared import-then-scan orchestrator for CLI and API entrypoints (ENH-01, D-04)."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from spcs.services.document_scan import DocumentScanService, ScanResult
from spcs.services.mount_validator import MountValidationError
from spcs.services.student_import import ImportResult, StudentImportService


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
        import_result = self._import.run(csv_path)

        if import_result.rejected > 0 or import_result.header_error:
            return ImportScanResult(import_result=import_result, scan_skipped=True)

        try:
            scan_result = self._scan.run()
        except MountValidationError as exc:
            return ImportScanResult(import_result=import_result, scan_error=str(exc))

        return ImportScanResult(import_result=import_result, scan_result=scan_result)
