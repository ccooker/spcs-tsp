"""Integration tests: audit_log startup events after bootstrap."""

import pytest
from sqlalchemy import select

from spcs.models.audit_log import AuditLog


STARTUP_EVENT_TYPES = ("startup.begin", "migration.success", "startup.complete")


@pytest.mark.integration
def test_audit_log_contains_startup_events(database_url: str | None) -> None:
    """After bootstrap, audit_log has startup.begin, migration.success, startup.complete."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import SessionLocal

    session = SessionLocal()
    try:
        for event_type in STARTUP_EVENT_TYPES:
            rows = session.scalars(
                select(AuditLog).where(AuditLog.event_type == event_type)
            ).all()
            assert rows, f"expected at least one audit_log row for {event_type}"
            assert all(row.actor == "system" for row in rows)
    finally:
        session.close()
