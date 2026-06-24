"""Integration tests for FastAPI health endpoint and OpenAPI docs.

Full INFR-05 Compose verification requires ``docker compose up`` and
``curl http://localhost:8000/api/v1/health``. TestClient tests below cover
app wiring without a running stack.
"""

import pytest
from fastapi.testclient import TestClient

from spcs.api.main import app

client = TestClient(app)


@pytest.mark.integration
def test_health_returns_ok() -> None:
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


@pytest.mark.integration
def test_openapi_docs_available() -> None:
    response = client.get("/docs")
    assert response.status_code == 200
