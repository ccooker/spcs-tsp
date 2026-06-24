"""Pydantic DTOs for import and scan run status polling (API-03, D-06)."""

from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, ConfigDict


class ImportRunResponse(BaseModel):
    """Poll response mirroring import_runs ORM columns."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    started_at: datetime
    completed_at: datetime | None
    status: str | None
    source_filename: str | None
    total_rows: int | None
    success_count: int | None
    error_count: int | None


class ScanRunResponse(BaseModel):
    """Poll response mirroring scan_runs ORM columns."""

    model_config = ConfigDict(from_attributes=True)

    id: int
    started_at: datetime
    completed_at: datetime | None
    status: str | None
    files_scanned: int | None
    files_linked: int | None
    orphans_found: int | None
