from fastapi.testclient import TestClient

from app.core.config import get_settings
from app.main import app

client = TestClient(app)


def test_health_returns_ok():
    response = client.get("/api/v1/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_health_db_connects_to_postgres(monkeypatch):
    """Docker'daki PostgreSQL ayakta olmalıdır (docker compose up -d).

    S6: sürüm ve saat dilimi yalnızca geliştirme modunda (DEBUG=true) döner.
    """
    monkeypatch.setattr(get_settings(), "debug", True)
    response = client.get("/api/v1/health/db")
    assert response.status_code == 200
    body = response.json()
    assert body["database"] == "postgresql"
    assert body["server_version"].startswith("16")
    assert body["timezone"] == "UTC"


def test_health_db_hides_version_outside_debug(monkeypatch):
    monkeypatch.setattr(get_settings(), "debug", False)
    body = client.get("/api/v1/health/db").json()
    assert body == {"status": "ok", "database": "postgresql"}
