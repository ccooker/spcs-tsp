"""Structured audit_log writes for startup events (D-18–D-21)."""

from __future__ import annotations

from datetime import UTC, datetime
from typing import Any

from sqlalchemy.orm import Session

from spcs.models.audit_log import AuditLog


def log_event(
    session: Session,
    event_type: str,
    details: dict[str, Any],
    actor: str = "system",
) -> None:
    """Insert an audit_log row and commit."""
    record = AuditLog(
        event_type=event_type,
        occurred_at=datetime.now(UTC),
        actor=actor,
        details=details,
    )
    session.add(record)
    session.commit()
