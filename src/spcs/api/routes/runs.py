"""Import and scan run status polling endpoints (API-03, D-06)."""

from __future__ import annotations

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import desc, select
from sqlalchemy.orm import Session

from spcs.api.deps import get_db
from spcs.models.import_runs import ImportRun
from spcs.models.scan_runs import ScanRun
from spcs.schemas.api.runs import ImportRunResponse, ScanRunResponse

router = APIRouter(tags=["runs"])


@router.get("/import-runs/latest", response_model=ImportRunResponse)
def get_latest_import_run(db: Session = Depends(get_db)) -> ImportRunResponse:
    """Return the most recent import run for dashboard activity panel (D-17)."""
    run = db.scalar(
        select(ImportRun).order_by(desc(ImportRun.started_at)).limit(1)
    )
    if run is None:
        raise HTTPException(status_code=404, detail="No import runs recorded")
    return ImportRunResponse.model_validate(run)


@router.get("/import-runs/{run_id}", response_model=ImportRunResponse)
def get_import_run(run_id: int, db: Session = Depends(get_db)) -> ImportRunResponse:
    """Return import run status and metrics for async polling."""
    run = db.get(ImportRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Import run not found")
    return ImportRunResponse.model_validate(run)


@router.get("/scan-runs/latest", response_model=ScanRunResponse)
def get_latest_scan_run(db: Session = Depends(get_db)) -> ScanRunResponse:
    """Return the most recent scan run for last-scan tile and activity panel (D-17)."""
    run = db.scalar(
        select(ScanRun).order_by(desc(ScanRun.started_at)).limit(1)
    )
    if run is None:
        raise HTTPException(status_code=404, detail="No scan runs recorded")
    return ScanRunResponse.model_validate(run)


@router.get("/scan-runs/{run_id}", response_model=ScanRunResponse)
def get_scan_run(run_id: int, db: Session = Depends(get_db)) -> ScanRunResponse:
    """Return scan run status and metrics for async polling."""
    run = db.get(ScanRun, run_id)
    if run is None:
        raise HTTPException(status_code=404, detail="Scan run not found")
    return ScanRunResponse.model_validate(run)
