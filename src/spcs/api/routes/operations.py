"""Import, scan, and workflow trigger endpoints (API-03)."""

from __future__ import annotations

import threading

from fastapi import APIRouter, HTTPException

from spcs.api.deps import resolve_import_path
from spcs.schemas.api.operations import (
    ImportAcceptedResponse,
    ImportRequest,
    ScanAcceptedResponse,
    WorkflowAcceptedResponse,
)
from spcs.services.document_scan import DocumentScanService, ScanAlreadyRunningError
from spcs.services.import_scan_workflow import ImportScanWorkflow
from spcs.services.student_import import StudentImportService

router = APIRouter(tags=["operations"])


@router.post("/import", status_code=202, response_model=ImportAcceptedResponse)
def trigger_import(body: ImportRequest) -> ImportAcceptedResponse:
    """Start CSV import asynchronously; poll GET /import-runs/{id} for status."""
    resolved_path = resolve_import_path(body.path)
    service = StudentImportService()
    run_id = service.begin_import_run(resolved_path)
    threading.Thread(
        target=lambda: service.execute_import(run_id, resolved_path),
        daemon=True,
    ).start()
    return ImportAcceptedResponse(import_run_id=run_id)


@router.post("/scan", status_code=202, response_model=ScanAcceptedResponse)
def trigger_scan() -> ScanAcceptedResponse:
    """Start document scan asynchronously; poll GET /scan-runs/{id} for status."""
    service = DocumentScanService()
    try:
        run_id = service.begin_scan_run()
    except ScanAlreadyRunningError as exc:
        raise HTTPException(status_code=409, detail="Scan already in progress") from exc
    threading.Thread(
        target=lambda: service.execute_scan(run_id),
        daemon=True,
    ).start()
    return ScanAcceptedResponse(scan_run_id=run_id)


@router.post(
    "/workflow/import-and-scan",
    status_code=202,
    response_model=WorkflowAcceptedResponse,
)
def trigger_workflow(body: ImportRequest) -> WorkflowAcceptedResponse:
    """Start combined import-then-scan workflow; poll each run ID separately."""
    resolved_path = resolve_import_path(body.path)
    workflow = ImportScanWorkflow()
    try:
        begin = workflow.begin_workflow(resolved_path)
    except ScanAlreadyRunningError as exc:
        raise HTTPException(status_code=409, detail="Scan already in progress") from exc
    import_run_id = begin.import_run_id
    scan_run_id = begin.scan_run_id
    threading.Thread(
        target=lambda: workflow.execute_workflow(
            import_run_id, scan_run_id, resolved_path
        ),
        daemon=True,
    ).start()
    return WorkflowAcceptedResponse(
        import_run_id=import_run_id,
        scan_run_id=scan_run_id,
    )
