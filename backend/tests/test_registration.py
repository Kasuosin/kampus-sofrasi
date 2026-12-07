"""Öğrenci kaydı ve üniversite e-postası doğrulama senaryoları (dok. §6.3)."""

import threading
from datetime import timedelta

from fastapi.testclient import TestClient
from sqlalchemy import select, update

from app.core.time import utcnow
from app.main import app
from app.models import AuditLog, EmailVerification, User, UserRole, UserStatus
from tests.conftest import STRONG_PASSWORD, add_student_to_registry, login

REGISTER = "/api/v1/auth/register"
VERIFY = "/api/v1/auth/verify-email"


def verify(client, code, student_no="9990000001", password=STRONG_PASSWORD):
    return client.post(VERIFY, json={"student_no": student_no, "code": code, "password": password})


def age_codes(db, seconds: int):
    """Hız sınırı testleri için kodların oluşturulma zamanını geriye alır."""
    db.execute(
        update(EmailVerification).values(
            created_at=EmailVerification.created_at - timedelta(seconds=seconds)
        )
    )
    db.commit()


# ---------------------------------------------------------------- kayıt isteği


def test_registered_student_receives_code_at_university_email(client, outbox, db):
    add_student_to_registry(db, email="ayse.ornek@ogr.deu.edu.tr")
    r = client.post(REGISTER, json={"student_no": "9990000001"})
    assert r.status_code == 202
    assert len(outbox.messages) == 1
    assert outbox.messages[0]["to"] == "ayse.ornek@ogr.deu.edu.tr"
    code = outbox.last_code()
    # Kod veritabanında düz metin olarak saklanmaz
    stored = db.scalar(select(EmailVerification))
    assert code not in stored.code_hash and len(stored.code_hash) == 64


def test_unknown_student_number_gets_identical_response_and_no_email(client, outbox, db):
    add_student_to_registry(db)
    known = client.post(REGISTER, json={"student_no": "9990000001"})
    unknown = client.post(REGISTER, json={"student_no": "1234567890"})
    assert unknown.status_code == known.status_code == 202
    assert unknown.json() == known.json()  # numara taraması yapılamaz
    assert len(outbox.messages) == 1


def test_inactive_registry_student_gets_no_code(client, outbox, db):
    add_student_to_registry(db, active=False)
    r = client.post(REGISTER, json={"student_no": "9990000001"})
    assert r.status_code == 202
    assert outbox.messages == []


def test_invalid_student_number_format_rejected(client, outbox):
    for bad in ["12", "abc12345", "9990000001' OR 1=1--", ""]:
        r = client.post(REGISTER, json={"student_no": bad})
        assert r.status_code == 422
        assert r.json()["code"] == "validation_error"


def test_resend_cooldown_blocks_immediate_second_code(client, outbox, db):
    add_student_to_registry(db)
    client.post(REGISTER, json={"student_no": "9990000001"})
    client.post(REGISTER, json={"student_no": "9990000001"})
    assert len(outbox.messages) == 1


def test_hourly_code_limit(client, outbox, db):
    add_student_to_registry(db)
    for _ in range(8):
        client.post(REGISTER, json={"student_no": "9990000001"})
        age_codes(db, 61)  # bekleme süresini atla, ama 1 saat içinde kal
    assert len(outbox.messages) == 5


def test_new_code_invalidates_previous_code(client, outbox, db):
    add_student_to_registry(db)
    client.post(REGISTER, json={"student_no": "9990000001"})
    old_code = outbox.last_code()
    age_codes(db, 61)
    client.post(REGISTER, json={"student_no": "9990000001"})
    new_code = outbox.last_code()
    if old_code != new_code:
        assert verify(client, old_code).status_code == 400
    assert verify(client, new_code).status_code == 201


# ---------------------------------------------------------------- doğrulama


def test_full_registration_creates_active_student_and_allows_login(client, outbox, db):
    add_student_to_registry(db)
    client.post(REGISTER, json={"student_no": "9990000001"})
    r = verify(client, outbox.last_code())
    assert r.status_code == 201

    user = db.scalar(select(User))
    assert user.role == UserRole.STUDENT
    assert user.status == UserStatus.ACTIVE
    assert user.email_verified_at is not None
    assert user.email is None and user.full_name is None  # kişisel veri tekrarlanmaz
    assert STRONG_PASSWORD not in user.password_hash

    assert login(client, "9990000001").status_code == 200
    assert db.scalar(select(AuditLog).where(AuditLog.action == "ACCOUNT_ACTIVATED")) is not None


def test_no_account_exists_before_email_verification(client, outbox, db):
    add_student_to_registry(db)
    client.post(REGISTER, json={"student_no": "9990000001"})
    assert db.scalar(select(User)) is None
    assert login(client, "9990000001").status_code == 401


def test_wrong_code_rejected_and_counted(client, outbox, db):
    add_student_to_registry(db)
    client.post(REGISTER, json={"student_no": "9990000001"})
    wrong = "000000" if outbox.last_code() != "000000" else "111111"
    r = verify(client, wrong)
    assert r.status_code == 400 and r.json()["code"] == "invalid_code"
    assert db.scalar(select(EmailVerification.attempts)) == 1


def test_code_invalidated_after_five_wrong_attempts(client, outbox, db):
    add_student_to_registry(db)
    client.post(REGISTER, json={"student_no": "9990000001"})
    code = outbox.last_code()
    wrong = "000000" if code != "000000" else "111111"
    codes = [verify(client, wrong).json()["code"] for _ in range(5)]
    assert codes[:4] == ["invalid_code"] * 4
    assert codes[4] == "too_many_attempts"
    # Doğru kod bile artık işe yaramaz
    assert verify(client, code).status_code == 400


def test_expired_code_rejected(client, outbox, db):
    add_student_to_registry(db)
    client.post(REGISTER, json={"student_no": "9990000001"})
    db.execute(update(EmailVerification).values(expires_at=utcnow() - timedelta(seconds=1)))
    db.commit()
    assert verify(client, outbox.last_code()).status_code == 400


def test_code_cannot_be_reused(client, outbox, db):
    add_student_to_registry(db)
    client.post(REGISTER, json={"student_no": "9990000001"})
    code = outbox.last_code()
    assert verify(client, code).status_code == 201
    assert verify(client, code, password="Baska-Parola-2026").status_code == 400


def test_code_of_one_student_does_not_work_for_another(client, outbox, db):
    add_student_to_registry(db, "9990000001")
    add_student_to_registry(db, "9990000002", name="Mehmet Deneme")
    client.post(REGISTER, json={"student_no": "9990000001"})
    code_1 = outbox.last_code()
    client.post(REGISTER, json={"student_no": "9990000002"})
    assert verify(client, code_1, student_no="9990000002").status_code == 400


def test_short_password_rejected_without_echoing_it(client, outbox, db):
    add_student_to_registry(db)
    client.post(REGISTER, json={"student_no": "9990000001"})
    r = verify(client, outbox.last_code(), password="kisa123")
    assert r.status_code == 422
    assert "kisa123" not in r.text
    assert r.json()["fields"][0]["field"] == "password"


def test_password_containing_student_number_rejected(client, outbox, db):
    add_student_to_registry(db)
    client.post(REGISTER, json={"student_no": "9990000001"})
    r = verify(client, outbox.last_code(), password="parola-9990000001")
    assert r.status_code == 422 and r.json()["code"] == "weak_password"
    assert db.scalar(select(User)) is None


def test_already_registered_student_gets_notice_not_code(client, outbox, db):
    add_student_to_registry(db)
    client.post(REGISTER, json={"student_no": "9990000001"})
    assert verify(client, outbox.last_code()).status_code == 201
    age_codes(db, 61)
    r = client.post(REGISTER, json={"student_no": "9990000001"})
    assert r.status_code == 202
    assert "zaten" in outbox.messages[-1]["subject"]
    assert "doğrulama kodunuz" not in outbox.messages[-1]["body"]


def test_concurrent_verification_creates_exactly_one_account(client, outbox, db):
    add_student_to_registry(db)
    client.post(REGISTER, json={"student_no": "9990000001"})
    code = outbox.last_code()
    results: list[int] = []

    def worker():
        with TestClient(app) as c:
            results.append(verify(c, code).status_code)

    threads = [threading.Thread(target=worker) for _ in range(5)]
    for t in threads:
        t.start()
    for t in threads:
        t.join()
    assert sorted(results) == [201, 400, 400, 400, 400]
    assert len(db.scalars(select(User)).all()) == 1
