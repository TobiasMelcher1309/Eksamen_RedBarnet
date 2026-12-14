from fastapi.testclient import TestClient

from app.core.config import settings
from app.main import app

client = TestClient(app)


def test_health_endpoint_remains_public() -> None:
    response = client.get("/health")
    assert response.status_code == 200


def test_api_endpoint_rejects_missing_key(monkeypatch) -> None:
    monkeypatch.setattr(settings, "api_key", "a" * 40)
    response = client.get("/api/donors")
    assert response.status_code == 401


def test_api_endpoint_rejects_wrong_key(monkeypatch) -> None:
    monkeypatch.setattr(settings, "api_key", "a" * 40)
    response = client.get("/api/donors", headers={"X-API-Key": "b" * 40})
    assert response.status_code == 401


def test_api_endpoint_requires_configured_key(monkeypatch) -> None:
    monkeypatch.setattr(settings, "api_key", "")
    response = client.get("/api/donors")
    assert response.status_code == 503


def test_churn_predictions_has_read_and_write_routes() -> None:
    routes = {
        (path, method.upper())
        for path, operations in app.openapi()["paths"].items()
        for method in operations
    }
    assert ("/api/churn/predictions", "GET") in routes
    assert ("/api/churn/predictions", "POST") in routes
