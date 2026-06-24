"""Shared pytest fixtures and configuration."""

from __future__ import annotations

import os
from datetime import UTC, datetime

import pytest


def pytest_configure(config: pytest.Config) -> None:
    config.addinivalue_line(
        "markers",
        "integration: marks tests that require a running Docker Compose stack",
    )


@pytest.fixture
def database_url() -> str | None:
    """Return DATABASE_URL when set for integration tests."""
    return os.environ.get("DATABASE_URL")


def _reset_stuck_running_scans() -> None:
    """Mark orphaned scan_runs rows stuck in running as failed."""
    from sqlalchemy import select

    from spcs.db.session import SessionLocal
    from spcs.models.scan_runs import ScanRun

    session = SessionLocal()
    try:
        runs = session.scalars(select(ScanRun).where(ScanRun.status == "running")).all()
        if not runs:
            return
        now = datetime.now(UTC)
        for run in runs:
            run.status = "failed"
            run.completed_at = now
        session.commit()
    finally:
        session.close()


@pytest.fixture(autouse=True)
def _isolate_async_scan_runs(request: pytest.FixtureRequest) -> None:
    """Clear scan mutex leaks from async API tests before each integration test."""
    if "integration" not in request.keywords:
        return
    if not os.environ.get("DATABASE_URL"):
        return
    _reset_stuck_running_scans()
