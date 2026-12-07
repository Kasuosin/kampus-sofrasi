"""Access token doğrulama ve refresh token (rotation, yeniden kullanım tespiti, çıkış)."""

from datetime import timedelta

import jwt

from app.core.config import get_settings
from app.core.security import JWT_ALGORITHM
from app.core.time import utcnow
from tests.conftest import auth_header, create_staff_user, login

ME = "/api/v1/auth/me"
REFRESH = "/api/v1/auth/refresh"
COOKIE = get_settings().refresh_cookie_name


def test_me_requires_token(client):
    r = client.get(ME)
    assert r.status_code == 401
    assert r.headers["www-authenticate"] == "Bearer"


def test_garbage_token_rejected(client):
    assert client.get(ME, headers=auth_header("bozuk.token.degeri")).status_code == 401


def test_expired_token_rejected(client, db):
    user = create_staff_user(db)
    now = utcnow()
    token = jwt.encode(
        {
            "sub": str(user.id),
            "role": "staff",
            "type": "access",
            "iat": now - timedelta(hours=1),
            "exp": now - timedelta(seconds=1),
        },
        get_settings().secret_key,
        algorithm=JWT_ALGORITHM,
    )
    assert client.get(ME, headers=auth_header(token)).status_code == 401


def test_token_for_deleted_user_rejected(client, db):
    import uuid

    from app.core.security import create_access_token

    token, _ = create_access_token(uuid.uuid4(), "admin")
    assert client.get(ME, headers=auth_header(token)).status_code == 401


def test_role_claim_in_token_is_not_trusted(client, db):
    """Token'daki rol değil, veritabanındaki rol geçerlidir."""
    from app.core.security import create_access_token

    staff = create_staff_user(db)
    forged_role_token, _ = create_access_token(staff.id, "admin")
    r = client.post(
        "/api/v1/admin/registry/import",
        headers=auth_header(forged_role_token),
        files={"file": ("x.csv", b"student_no,full_name,email\n", "text/csv")},
    )
    assert r.status_code == 403


def test_refresh_rotates_token(client, db):
    create_staff_user(db)
    first = login(client, "gorevli@example.edu.tr")
    old_cookie = first.cookies[COOKIE]

    r = client.post(REFRESH)
    assert r.status_code == 200
    new_cookie = r.cookies[COOKIE]
    assert new_cookie != old_cookie
    assert client.get(ME, headers=auth_header(r.json()["access_token"])).status_code == 200


def test_refresh_without_cookie_rejected(client):
    assert client.post(REFRESH).status_code == 401


def test_reused_refresh_token_revokes_all_sessions(client, db):
    create_staff_user(db)
    from sqlalchemy import update

    from app.models import RefreshToken

    old_cookie = login(client, "gorevli@example.edu.tr").cookies[COOKIE]
    rotated = client.post(REFRESH)
    new_cookie = rotated.cookies[COOKIE]

    # Saldırgan eski (çalınmış) token'ı tolerans süresinden SONRA kullanır
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.revoked_at.is_not(None))
        .values(revoked_at=utcnow() - timedelta(seconds=31))
    )
    db.commit()
    client.cookies.clear()
    client.cookies.set(COOKIE, old_cookie, path="/api/v1/auth")
    r = client.post(REFRESH)
    assert r.status_code == 401 and r.json()["code"] == "invalid_session"

    # → meşru kullanıcının güncel oturumu da kapatılmıştır
    client.cookies.clear()
    client.cookies.set(COOKIE, new_cookie, path="/api/v1/auth")
    assert client.post(REFRESH).status_code == 401


def test_two_tabs_refreshing_at_once_do_not_kill_session(client, db):
    """Aynı cookie ile art arda gelen ikinci yenileme (iki sekme yarışı) oturumları kapatmaz."""
    create_staff_user(db)
    old_cookie = login(client, "gorevli@example.edu.tr").cookies[COOKIE]
    first = client.post(REFRESH)  # 1. sekme
    new_cookie = first.cookies[COOKIE]

    client.cookies.clear()
    client.cookies.set(COOKIE, old_cookie, path="/api/v1/auth")
    second = client.post(REFRESH)  # 2. sekme, eski cookie ile
    assert second.status_code == 401 and second.json()["code"] == "refresh_race"
    assert "set-cookie" not in second.headers  # yeni token verilmedi

    # 2. sekme tarayıcıdaki güncel cookie ile tekrar dener → başarılı
    client.cookies.clear()
    client.cookies.set(COOKIE, new_cookie, path="/api/v1/auth")
    assert client.post(REFRESH).status_code == 200


def test_logout_revokes_refresh_token(client, db):
    create_staff_user(db)
    cookie = login(client, "gorevli@example.edu.tr").cookies[COOKIE]
    assert client.post("/api/v1/auth/logout").status_code == 204

    client.cookies.clear()
    client.cookies.set(COOKIE, cookie, path="/api/v1/auth")
    assert client.post(REFRESH).status_code == 401


def test_expired_refresh_token_rejected(client, db):
    from sqlalchemy import update

    from app.models import RefreshToken

    create_staff_user(db)
    login(client, "gorevli@example.edu.tr")
    db.execute(update(RefreshToken).values(expires_at=utcnow() - timedelta(seconds=1)))
    db.commit()
    assert client.post(REFRESH).status_code == 401
