"""S6 güvenlik denetimi testleri: hata yanıtlarında sızıntı, token sahteciliği, CORS, LIKE joker
karakterleri, ek hız sınırları ve üretim ortamı korumaları."""

import base64
import json
from datetime import UTC, datetime, timedelta

import jwt
import pytest
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import app
from app.models import UserRole
from tests.factories import make_staff, make_student, token

# ------------------------------------------------------------------ hata yanıtları


def test_unknown_route_returns_standard_turkish_error(client):
    r = client.get("/api/v1/olmayan-adres")
    assert r.status_code == 404
    assert r.json() == {"detail": "İstenen adres bulunamadı.", "code": "not_found"}
    r = client.delete("/api/v1/health")
    assert r.status_code == 405 and r.json()["code"] == "method_not_allowed"


def test_unexpected_error_does_not_leak_internals(db, monkeypatch):
    from app.services import listings as listing_service

    def boom(*_a, **_k):
        raise RuntimeError("SELECT * FROM users WHERE gizli_sutun = 'sızıntı'")

    monkeypatch.setattr(listing_service, "visible_to_students", boom)
    student = make_student(db)
    with TestClient(app, raise_server_exceptions=False) as c:
        r = c.get("/api/v1/listings", headers=token(student))
    assert r.status_code == 500
    assert r.json()["code"] == "internal_error"
    assert "SELECT" not in r.text and "gizli" not in r.text and "Traceback" not in r.text


def test_validation_error_does_not_echo_input(client):
    secret = "Bu-Parola-Yanita-Donmemeli-" + "x" * 200
    r = client.post("/api/v1/auth/login", json={"username": "a", "password": secret})
    assert r.status_code == 422
    assert secret not in r.text


def test_login_error_does_not_reveal_account_existence(client, db):
    make_staff(db, email="var@example.edu.tr")
    a = client.post(
        "/api/v1/auth/login",
        json={"username": "var@example.edu.tr", "password": "Yanlis-Parola-99"},
    )
    b = client.post(
        "/api/v1/auth/login",
        json={"username": "yok@example.edu.tr", "password": "Yanlis-Parola-99"},
    )
    assert a.status_code == b.status_code == 401
    assert a.json() == b.json()


# ------------------------------------------------------------------ token sahteciliği


def _b64(d: dict) -> str:
    return base64.urlsafe_b64encode(json.dumps(d).encode()).rstrip(b"=").decode()


def test_alg_none_token_rejected(client, db):
    admin = make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)
    now = int(datetime.now(UTC).timestamp())
    payload = {
        "sub": str(admin.id),
        "role": "admin",
        "type": "access",
        "ver": 0,
        "iat": now,
        "exp": now + 600,
    }
    forged = f"{_b64({'alg': 'none', 'typ': 'JWT'})}.{_b64(payload)}."
    r = client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {forged}"})
    assert r.status_code == 401


def test_token_signed_with_other_key_or_tampered_role_rejected(client, db):
    student = make_student(db)
    now = datetime.now(UTC)
    payload = {
        "sub": str(student.id),
        "role": "admin",
        "type": "access",
        "ver": 0,
        "iat": now,
        "exp": now + timedelta(minutes=5),
    }
    other = jwt.encode(payload, "baska-bir-anahtar-" + "y" * 32, algorithm="HS256")
    assert (
        client.get("/api/v1/admin/users", headers={"Authorization": f"Bearer {other}"}).status_code
        == 401
    )
    # Geçerli imzalı öğrenci token'ı ile yönetici uç noktası: rol veritabanından okunur → 403
    assert client.get("/api/v1/admin/users", headers=token(student)).status_code == 403


def test_expired_token_rejected(client, db):
    student = make_student(db)
    past = datetime.now(UTC) - timedelta(hours=1)
    t = jwt.encode(
        {
            "sub": str(student.id),
            "role": "student",
            "type": "access",
            "ver": 0,
            "iat": past,
            "exp": past + timedelta(minutes=15),
        },
        get_settings().secret_key,
        algorithm="HS256",
    )
    assert (
        client.get("/api/v1/auth/me", headers={"Authorization": f"Bearer {t}"}).status_code == 401
    )


# ------------------------------------------------------------------ CORS


def test_cors_rejects_unknown_origin(client):
    r = client.options(
        "/api/v1/auth/login",
        headers={"Origin": "https://kotu-site.example", "Access-Control-Request-Method": "POST"},
    )
    assert "access-control-allow-origin" not in {k.lower() for k in r.headers}
    allowed = get_settings().cors_origin_list[0]
    r = client.options(
        "/api/v1/auth/login", headers={"Origin": allowed, "Access-Control-Request-Method": "POST"}
    )
    assert r.headers.get("access-control-allow-origin") == allowed


# ------------------------------------------------------------------ arama


def test_user_search_treats_like_wildcards_literally(client, db):
    admin = make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)
    make_student(db, "9990000001")
    make_student(db, "9990000002")
    r = client.get(
        "/api/v1/admin/users", params={"role": "student", "q": "%"}, headers=token(admin)
    )
    assert r.status_code == 200 and r.json() == []
    r = client.get(
        "/api/v1/admin/users", params={"role": "student", "q": "_"}, headers=token(admin)
    )
    assert r.json() == []
    r = client.get(
        "/api/v1/admin/users", params={"role": "student", "q": "0000001"}, headers=token(admin)
    )
    assert [u["student_no"] for u in r.json()] == ["9990000001"]


# ------------------------------------------------------------------ ek hız sınırları


def test_refresh_endpoint_rate_limited(client, monkeypatch):
    from app.core import ratelimit

    assert ratelimit.LIMITS["auth_refresh"] == (
        600,
        60,
    )  # NAT arkasındaki normal kullanım için cömert
    monkeypatch.setitem(ratelimit.LIMITS, "auth_refresh", (5, 60))
    codes = [client.post("/api/v1/auth/refresh").status_code for _ in range(7)]
    assert codes[:5] == [401] * 5 and codes[-1] == 429


def test_reports_rate_limited(client, db):
    admin = make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)
    q = {"from": "2026-12-01", "to": "2026-12-07"}
    codes = [
        client.get("/api/v1/admin/reports", params=q, headers=token(admin)).status_code
        for _ in range(31)
    ]
    assert codes[:30] == [200] * 30 and codes[-1] == 429


# ------------------------------------------------------------------ üretim korumaları


def _prod(**over):
    base = {
        "app_env": "production",
        "debug": False,
        "email_backend": "smtp",
        "cookie_secure": True,
        "secret_key": "z" * 48,
        "rate_limit_enabled": True,
        "cors_origins": "https://yemek.example.edu.tr",
        "database_url": "postgresql+psycopg://u:p@127.0.0.1:5432/x",
    }
    base.update(over)
    return Settings(_env_file=None, **base)


def test_production_settings_valid_baseline():
    assert _prod().is_production


@pytest.mark.parametrize(
    "over",
    [
        {"debug": True},
        {"email_backend": "console"},
        {"cookie_secure": False},
        {"secret_key": "change-me-" + "a" * 40},
        {"rate_limit_enabled": False},
        {"cors_origins": "http://yemek.example.edu.tr"},
    ],
)
def test_production_refuses_insecure_settings(over):
    with pytest.raises(ValueError, match="Üretim için güvensiz ayarlar"):
        _prod(**over)


def test_short_secret_key_rejected():
    with pytest.raises(ValueError):
        _prod(secret_key="kisa")
