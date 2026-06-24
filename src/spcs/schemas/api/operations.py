"""Pydantic DTOs for import, scan, and workflow operation triggers (API-03)."""

from __future__ import annotations

from pydantic import BaseModel


class ImportRequest(BaseModel):
    """JSON body for import and combined workflow POST endpoints (D-04)."""

    path: str | None = None


class ImportAcceptedResponse(BaseModel):
    """202 Accepted response for CSV import trigger (D-05)."""

    import_run_id: int
    status: str = "running"


class ScanAcceptedResponse(BaseModel):
    """202 Accepted response for document scan trigger."""

    scan_run_id: int
    status: str = "running"


class WorkflowAcceptedResponse(BaseModel):
    """202 Accepted response for combined import-and-scan workflow (D-07)."""

    import_run_id: int
    scan_run_id: int | None
    scan_skipped: bool = False
    status: str = "running"
