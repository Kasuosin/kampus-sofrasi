"""Giriş, hesap kilitleme ve hesap durumu senaryoları."""

from datetime import timedelta

from sqlalchemy import select, update

from app.core.time import utcnow
from app.models import AuditLog, StudentRegistry, User, UserRole, UserStatus
from tests.conftest import (
    STRONG_PASSWORD,
    add_student_to_registry,
    auth_header,
    create_staff_user,
    login,
    register_student,
)


def test_student_login_with_student_number(client, outbox, db):
    add_student_to_registry(db, name="Ayşe Örnek", email="ayse@ogr.deu.edu.tr")
    register_student(client, outbox)
    r = login(client, "9990000001")
    assert r.status_code == 200
    body = r.json()
    assert body["token_type"] == "bearer"
    assert body["user"]["role"] == "student"
    assert body["user"]["display_name"] == "Ayşe Örnek"
    assert body["user"]["student_no"] == "9990000001"
    assert r.headers["cache-control"] == "no-store"


def test_refresh_cookie_is_httponly_and_strict(client, outbox, db):
    add_student_to_registry(db)
    register_student(client, outbox)
    r = login(client, "9990000001")
    cookie = r.headers["set-cookie"].lower()
    assert "httponly" in cookie
    assert "samesite=strict" in cookie
    assert "path=/api/v1/auth" in cookie
    # Refresh token yanıt gövdesinde dönmez
    assert "refresh" not in r.json()


def test_staff_login_with_email_case_insensitive(client, db):
    create_staff_user(db, email="gorevli@example.edu.tr")
    r = login(client, "  GOREVLI@Example.edu.tr ")
    assert r.status_code == 200
    assert r.json()["user"]["role"] == "staff"
    assert r.json()["user"]["student_no"] is None


def test_wrong_password_and_unknown_user_give_identical_error(client, db):
    create_staff_user(db)
    wrong = login(client, "gorevli@example.edu.tr", "Yanlis-Parola-123")
    unknown = login(client, "yok@example.edu.tr", "Yanlis-Parola-123")
    assert wrong.status_code == unknown.status_code == 401
    assert wrong.json() == unknown.json()


def test_account_locks_after_five_failures_even_for_correct_password(client, db):
    user = create_staff_user(db)
    for _ in range(5):
        assert login(client, "gorevli@example.edu.tr", "Yanlis-Parola-123").status_code == 401
    r = login(client, "gorevli@example.edu.tr", STRONG_PASSWORD)
    assert r.status_code == 429 and r.json()["code"] == "account_locked"
    assert db.scalar(select(AuditLog).where(AuditLog.action == "LOGIN_LOCKED")) is not None

    # Kilit süresi dolunca doğru parolayla girilebilir ve sayaç sıfırlanır
    db.execute(
        update(User).where(User.id == user.id).values(locked_until=utcnow() - timedelta(seconds=1))
    )
    db.commit()
    assert login(client, "gorevli@example.edu.tr").status_code == 200
    db.refresh(user)
    assert user.failed_login_attempts == 0 and user.locked_until is None


def test_successful_login_resets_failed_counter(client, db):
    user = create_staff_user(db)
    for _ in range(3):
        login(client, "gorevli@example.edu.tr", "Yanlis-Parola-123")
    assert login(client, "gorevli@example.edu.tr").status_code == 200
    db.refresh(user)
    assert user.failed_login_attempts == 0


def test_suspended_user_cannot_login_but_status_hidden_on_wrong_password(client, db):
    create_staff_user(db, status=UserStatus.SUSPENDED)
    wrong = login(client, "gorevli@example.edu.tr", "Yanlis-Parola-123")
    assert wrong.status_code == 401  # durum, parola bilinmeden açıklanmaz
    right = login(client, "gorevli@example.edu.tr")
    assert right.status_code == 403 and right.json()["code"] == "account_suspended"


def test_deactivated_registry_blocks_login_and_existing_token(client, outbox, db):
    add_student_to_registry(db)
    register_student(client, outbox)
    token = login(client, "9990000001").json()["access_token"]
    assert client.get("/api/v1/auth/me", headers=auth_header(token)).status_code == 200

    db.execute(update(StudentRegistry).values(is_active=False))
    db.commit()

    r = client.get("/api/v1/auth/me", headers=auth_header(token))
    assert r.status_code == 403 and r.json()["code"] == "student_inactive"
    assert login(client, "9990000001").status_code == 403


def test_disabled_user_loses_access_immediately(client, db):
    user = create_staff_user(db)
    token = login(client, "gorevli@example.edu.tr").json()["access_token"]
    db.execute(update(User).where(User.id == user.id).values(status=UserStatus.DISABLED))
    db.commit()
    r = client.get("/api/v1/auth/me", headers=auth_header(token))
    assert r.status_code == 403


def test_me_returns_own_profile(client, outbox, db):
    add_student_to_registry(db, name="Ayşe Örnek", email="ayse@ogr.deu.edu.tr")
    register_student(client, outbox)
    token = login(client, "9990000001").json()["access_token"]
    me = client.get("/api/v1/auth/me", headers=auth_header(token)).json()
    assert me == {
        "id": me["id"],
        "role": "student",
        "display_name": "Ayşe Örnek",
        "email": "ayse@ogr.deu.edu.tr",
        "student_no": "9990000001",
    }


def test_admin_login(client, db):
    create_staff_user(db, role=UserRole.ADMIN, email="admin@example.edu.tr")
    r = login(client, "admin@example.edu.tr")
    assert r.status_code == 200 and r.json()["user"]["role"] == "admin"


def test_password_is_never_logged_in_audit(client, db):
    create_staff_user(db)
    login(client, "gorevli@example.edu.tr", "Gizli-Yanlis-Parola-1")
    login(client, "gorevli@example.edu.tr")
    for log in db.scalars(select(AuditLog)).all():
        assert "Gizli-Yanlis-Parola-1" not in str(log.details)
        assert STRONG_PASSWORD not in str(log.details)
