"""Parola sıfırlama: e-postaya kod, ortak kod kuralları, oturumların sonlandırılması."""

from datetime import timedelta

from sqlalchemy import select, update

from app.core.time import utcnow
from app.models import (
    AuditLog,
    EmailVerification,
    RefreshToken,
    RevokeReason,
    User,
    UserStatus,
)
from tests.conftest import (
    STRONG_PASSWORD,
    add_student_to_registry,
    auth_header,
    create_staff_user,
    login,
    register_student,
)

REQ = "/api/v1/auth/password-reset/request"
CONFIRM = "/api/v1/auth/password-reset/confirm"
NEW = "Yeni-Guclu-Parola-2027"


def confirm(client, code, username="9990000001", new_password=NEW):
    return client.post(
        CONFIRM, json={"username": username, "code": code, "new_password": new_password}
    )


def student_ready(client, outbox, db):
    add_student_to_registry(db, email="ayse@ogr.deu.edu.tr")
    register_student(client, outbox)
    outbox.messages.clear()


def test_reset_code_sent_to_university_email_and_response_is_generic(client, outbox, db):
    student_ready(client, outbox, db)
    known = client.post(REQ, json={"username": "9990000001"})
    unknown = client.post(REQ, json={"username": "1234567890"})
    assert known.status_code == unknown.status_code == 202
    assert known.json() == unknown.json()
    assert len(outbox.messages) == 1
    assert outbox.messages[0]["to"] == "ayse@ogr.deu.edu.tr"
    assert "sıfırlama" in outbox.messages[0]["subject"].lower()


def test_successful_reset_changes_password_and_ends_all_sessions(client, outbox, db):
    student_ready(client, outbox, db)
    session = login(client, "9990000001")
    old_access = session.json()["access_token"]
    assert client.get("/api/v1/auth/me", headers=auth_header(old_access)).status_code == 200

    client.post(REQ, json={"username": "9990000001"})
    r = confirm(client, outbox.last_code())
    assert r.status_code == 200

    # Eski access token süresi dolmadan geçersiz (token_version)
    r = client.get("/api/v1/auth/me", headers=auth_header(old_access))
    assert r.status_code == 401
    # Tüm refresh token'lar iptal
    assert client.post("/api/v1/auth/refresh").status_code == 401
    reasons = set(db.scalars(select(RefreshToken.revoked_reason)).all())
    assert RevokeReason.PASSWORD_RESET in reasons and None not in reasons
    # Eski parola çalışmaz, yeni parola çalışır
    assert login(client, "9990000001").status_code == 401
    assert login(client, "9990000001", NEW).status_code == 200
    # Bilgilendirme e-postası
    assert "değiştirildi" in outbox.messages[-1]["subject"]
    assert db.scalar(select(AuditLog).where(AuditLog.action == "PASSWORD_RESET_COMPLETED"))


def test_reset_unlocks_locked_account(client, outbox, db):
    student_ready(client, outbox, db)
    for _ in range(5):
        login(client, "9990000001", "Yanlis-Parola-123")
    assert login(client, "9990000001").status_code == 429
    client.post(REQ, json={"username": "9990000001"})
    confirm(client, outbox.last_code())
    assert login(client, "9990000001", NEW).status_code == 200


def test_staff_can_reset_via_account_email(client, outbox, db):
    create_staff_user(db, email="gorevli@example.edu.tr")
    client.post(REQ, json={"username": "GOREVLI@example.edu.tr"})
    assert outbox.messages[-1]["to"] == "gorevli@example.edu.tr"
    r = confirm(client, outbox.last_code(), username="gorevli@example.edu.tr")
    assert r.status_code == 200
    assert login(client, "gorevli@example.edu.tr", NEW).status_code == 200


def test_same_code_rules_as_registration(client, outbox, db):
    student_ready(client, outbox, db)
    client.post(REQ, json={"username": "9990000001"})
    code = outbox.last_code()
    wrong = "000000" if code != "000000" else "111111"
    results = [confirm(client, wrong).json()["code"] for _ in range(5)]
    assert results == ["invalid_code"] * 4 + ["too_many_attempts"]
    assert confirm(client, code).status_code == 400  # 5 hatadan sonra doğru kod da geçersiz


def test_expired_reset_code_rejected(client, outbox, db):
    student_ready(client, outbox, db)
    client.post(REQ, json={"username": "9990000001"})
    db.execute(
        update(EmailVerification)
        .where(EmailVerification.user_id.is_not(None))
        .values(expires_at=utcnow() - timedelta(seconds=1))
    )
    db.commit()
    assert confirm(client, outbox.last_code()).status_code == 400


def test_reset_cooldown_and_hourly_limit(client, outbox, db):
    student_ready(client, outbox, db)
    client.post(REQ, json={"username": "9990000001"})
    client.post(REQ, json={"username": "9990000001"})
    assert len(outbox.messages) == 1  # 60 sn bekleme
    for _ in range(8):
        db.execute(
            update(EmailVerification).values(
                created_at=EmailVerification.created_at - timedelta(seconds=61)
            )
        )
        db.commit()
        client.post(REQ, json={"username": "9990000001"})
    assert len(outbox.messages) == 5  # saatte en fazla 5


def test_registration_code_cannot_be_used_for_reset(client, outbox, db):
    add_student_to_registry(db)
    client.post("/api/v1/auth/register", json={"student_no": "9990000001"})
    reg_code = outbox.last_code()
    client.post(
        "/api/v1/auth/verify-email",
        json={"student_no": "9990000001", "code": reg_code, "password": STRONG_PASSWORD},
    )
    assert confirm(client, reg_code).status_code == 400


def test_weak_password_does_not_consume_code(client, outbox, db):
    student_ready(client, outbox, db)
    client.post(REQ, json={"username": "9990000001"})
    code = outbox.last_code()
    r = confirm(client, code, new_password="abc-9990000001-xyz")
    assert r.status_code == 422 and r.json()["code"] == "weak_password"
    assert confirm(client, code).status_code == 200  # kod hâlâ geçerli


def test_suspended_or_unknown_user_gets_no_email(client, outbox, db):
    student_ready(client, outbox, db)
    db.execute(update(User).values(status=UserStatus.SUSPENDED))
    db.commit()
    client.post(REQ, json={"username": "9990000001"})
    client.post(REQ, json={"username": "yok@example.edu.tr"})
    assert outbox.messages == []


def test_reset_code_for_one_user_does_not_work_for_another(client, outbox, db):
    add_student_to_registry(db, "9990000001")
    add_student_to_registry(db, "9990000002", name="Mehmet Deneme")
    register_student(client, outbox, "9990000001")
    register_student(client, outbox, "9990000002")
    client.post(REQ, json={"username": "9990000001"})
    code = outbox.last_code()
    assert confirm(client, code, username="9990000002").status_code == 400
