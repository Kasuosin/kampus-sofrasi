"""S6: Tüm API uç noktaları için rol/yetki matrisi.

Uç noktalar OpenAPI şemasından OTOMATİK okunur: yeni bir uç nokta eklenip aşağıdaki sınıflardan
birine konmazsa test başarısız olur (yetki kontrolü unutulmuş bir uç nokta sessizce geçemez).
Her korumalı uç nokta; oturumsuz (401), geçersiz token (401) ve yetkisiz rollerle (403) çağrılır.
"""

import uuid

import pytest

from app.main import app
from app.models import UserRole
from tests.factories import make_staff, make_student, token

PUBLIC = {
    ("GET", "/api/v1/health"),
    ("GET", "/api/v1/health/db"),
    ("POST", "/api/v1/auth/login"),
    ("POST", "/api/v1/auth/logout"),
    ("POST", "/api/v1/auth/refresh"),
    ("POST", "/api/v1/auth/register"),
    ("POST", "/api/v1/auth/verify-email"),
    ("POST", "/api/v1/auth/password-reset/request"),
    ("POST", "/api/v1/auth/password-reset/confirm"),
}
ANY_LOGGED_IN = {("GET", "/api/v1/auth/me")}
STUDENT_PREFIXES = ("/api/v1/listings", "/api/v1/reservations", "/api/v1/me/", "/api/v1/support/")


def _endpoints():
    out = []
    for path, ops in app.openapi()["paths"].items():
        for method in ops:
            out.append((method.upper(), path))
    return sorted(out)


def _allowed_role(method, path):
    if (method, path) in PUBLIC:
        return "public"
    if (method, path) in ANY_LOGGED_IN:
        return "any"
    if path.startswith("/api/v1/admin/"):
        return UserRole.ADMIN
    if path.startswith("/api/v1/staff/"):
        return UserRole.STAFF
    if path.startswith(STUDENT_PREFIXES):
        return UserRole.STUDENT
    return None


ENDPOINTS = _endpoints()
PROTECTED = [e for e in ENDPOINTS if _allowed_role(*e) not in ("public", None)]


def _url(path):
    # Yol parametreleri geçerli biçimde (UUID) ama var olmayan kayıtla doldurulur
    parts = []
    for p in path.split("/"):
        parts.append(str(uuid.uuid4()) if p.startswith("{") else p)
    return "/".join(parts)


def _call(client, method, path, headers=None):
    kw = {"headers": headers or {}}
    if method in ("POST", "PUT", "PATCH"):
        kw["json"] = {}
    return client.request(method, _url(path), **kw)


def test_every_endpoint_is_classified():
    unclassified = [e for e in ENDPOINTS if _allowed_role(*e) is None]
    assert unclassified == [], f"Yetki sınıfı tanımlanmamış uç noktalar: {unclassified}"
    assert len(ENDPOINTS) >= 64


@pytest.mark.parametrize(("method", "path"), PROTECTED)
def test_requires_authentication(client, method, path):
    r = _call(client, method, path)
    assert r.status_code == 401, r.text
    r = _call(client, method, path, {"Authorization": "Bearer gecersiz.token.degeri"})
    assert r.status_code == 401, r.text


@pytest.fixture
def users(db):
    return {
        UserRole.STUDENT: make_student(db),
        UserRole.STAFF: make_staff(db),
        UserRole.ADMIN: make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN),
    }


@pytest.mark.parametrize(("method", "path"), [e for e in PROTECTED if _allowed_role(*e) != "any"])
def test_other_roles_forbidden(client, users, method, path):
    allowed = _allowed_role(method, path)
    for role, user in users.items():
        r = _call(client, method, path, token(user))
        if role == allowed:
            # İzinli rol yetki aşamasını geçer: 401/403 almamalı (404/422/409 vb. olabilir)
            assert r.status_code not in (401, 403), f"{role} {method} {path}: {r.text}"
        else:
            assert r.status_code == 403, f"{role} {method} {path}: {r.status_code} {r.text}"
            assert r.json()["code"] == "forbidden"
