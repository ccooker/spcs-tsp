"""Integration smoke test: app container can connect to PostgreSQL via SQLAlchemy."""

import os

import pytest


@pytest.mark.integration
def test_engine_connects(database_url: str | None) -> None:
    """Open a SQLAlchemy connection when DATABASE_URL points at a running stack."""
    if not database_url:
        pytest.skip("DATABASE_URL not set — run against Docker Compose stack")

    from spcs.db.session import engine

    with engine.connect() as connection:
        assert connection is not None
