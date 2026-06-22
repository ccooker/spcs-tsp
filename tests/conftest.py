"""Shared pytest fixtures and configuration."""

import os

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
