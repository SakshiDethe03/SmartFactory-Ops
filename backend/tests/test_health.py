"""Tests for health check, CORS middleware, and OpenAPI/Swagger documentation."""

from fastapi.testclient import TestClient
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session


def test_root_discovery_endpoint(client: TestClient) -> None:
    """Root endpoint returns API discovery links including Swagger /docs."""
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["docs"] == "/docs"
    assert body["health"] == "/api/v1/health"


def test_health_check_ok(client: TestClient) -> None:
    """Health endpoint returns 200 and reports connected database."""
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "healthy"
    assert body["database"] == "connected"
    assert body["service"] == "SmartFactory ERP API"
    assert "timestamp" in body


def test_health_check_degraded_when_db_fails(
    client: TestClient,
    db_session: Session,
    monkeypatch,
) -> None:
    """Health endpoint returns 503 degraded when database probe fails."""

    def _failing_execute(*_args, **_kwargs):
        raise SQLAlchemyError("Simulated DB connection loss")

    monkeypatch.setattr(db_session, "execute", _failing_execute)
    response = client.get("/api/v1/health")
    assert response.status_code == 503
    body = response.json()
    assert body["status"] == "degraded"
    assert body["database"] == "unavailable"


def test_cors_headers_for_react_frontend(client: TestClient) -> None:
    """CORS preflight allows configured React frontend origin."""
    response = client.options(
        "/api/v1/health",
        headers={
            "Origin": "http://localhost:5173",
            "Access-Control-Request-Method": "GET",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:5173"


def test_swagger_and_openapi_available(client: TestClient) -> None:
    """Swagger UI and OpenAPI JSON are served and include Milestone 1 endpoints."""
    docs_res = client.get("/docs")
    assert docs_res.status_code == 200
    assert "Swagger UI" in docs_res.text

    openapi_res = client.get("/openapi.json")
    assert openapi_res.status_code == 200
    spec = openapi_res.json()
    assert spec["info"]["title"] == "SmartFactory ERP API"
    paths = spec["paths"]
    assert "/api/v1/health" in paths
    assert "/api/v1/auth/login" in paths
    assert "/api/v1/auth/login/json" in paths
    assert "/api/v1/auth/register" in paths
    assert "/api/v1/auth/me" in paths
    assert "/api/v1/users" in paths
    assert "/api/v1/roles" in paths
