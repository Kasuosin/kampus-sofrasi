from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_db_connects_to_postgres():
    """Docker'daki PostgreSQL ayakta olmalıdır (docker compose up -d)."""
    response = client.get("/api/v1/health/db")
    assert response.status_code == 200
    body = response.json()
    assert body["database"] == "postgresql"
    assert body["server_version"].startswith("16")
    assert body["timezone"] == "UTC"
