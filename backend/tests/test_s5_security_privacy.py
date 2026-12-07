"""S5: KVKK gerekçe anonimleştirme, IP hız sınırı, şüpheli işlem kayıtları, güvenlik başlıkları."""

from datetime import date, timedelta

import pytest
from sqlalchemy import func, select

from app.core.config import get_settings
from app.jobs.maintenance import run_maintenance
from app.models import AuditLog, SupportApplication, SupportApplicationStatus, UserRole
from app.services import stats
from tests.conftest import STRONG_PASSWORD, create_staff_user
from tests.factories import make_staff, make_student, token

A = "/api/v1/admin"


@pytest.fixture
def admin(db, fake_clock):
    fake_clock.set_istanbul(2026, 12, 7, 12, 0)
    return make_staff(db, email="admin@example.edu.tr", role=UserRole.ADMIN)


def application(db, student, status, decided_days_ago, now, statement="Ailevi nedenler", **kw):
    decided = now - timedelta(days=decided_days_ago)
    app_ = SupportApplication(
        student_id=student.id,
        status=status,
        statement=statement,
        submitted_at=decided - timedelta(days=2),
        decided_at=decided,
        decision_note="Belge görüldü",
        **kw,
    )
    db.add(app_)
    db.commit()
    return app_


# ------------------------------------------------------------------ anonimleştirme


def test_statements_anonymized_after_retention(client, db, admin, fake_clock):
    now = fake_clock.now
    s1, s2, s3, s4, s5 = (make_student(db, f"999000010{i}") for i in range(5))
    old_rejected = application(db, s1, SupportApplicationStatus.REJECTED, 366, now)
    recent_rejected = application(db, s2, SupportApplicationStatus.REJECTED, 300, now)
    old_expired = application(
        db,
        s3,
        SupportApplicationStatus.EXPIRED,
        500,
        now,
        valid_until=date(2025, 6, 30),
        expired_at=now - timedelta(days=400),
    )
    # Halen geçerli onay ve bekleyen başvuru: süreleri ne olursa olsun dokunulmaz
    approved = application(
        db, s4, SupportApplicationStatus.APPROVED, 400, now, valid_until=date(2027, 1, 31)
    )
    pending = SupportApplication(
        student_id=s5.id,
        status=SupportApplicationStatus.PENDING,
        statement="Bekleyen",
        submitted_at=now - timedelta(days=800),
    )
    db.add(pending)
    db.commit()
    before = stats.overview(db)["applications"]

    result = run_maintenance(now)
    assert result["anonymized"] == 2
    db.expire_all()
    for a in (old_rejected, old_expired):
        assert a.statement is None and a.decision_note is None and a.anonymized_at == now
        assert a.status in ("REJECTED", "EXPIRED") and a.decided_at is not None  # durum korunur
    for a in (recent_rejected, approved, pending):
        assert a.statement is not None and a.anonymized_at is None
    # İstatistikler değişmez
    assert stats.overview(db)["applications"] == before
    # Toplu tek kayıt; içerik veya öğrenci kimliği yazılmaz
    logs = db.scalars(
        select(AuditLog).where(AuditLog.action == "SUPPORT_APPLICATIONS_ANONYMIZED")
    ).all()
    assert len(logs) == 1 and logs[0].details == {"count": 2, "retention_days": 365}
    assert logs[0].entity_id is None and "Ailevi" not in str(logs[0].details)


def test_anonymization_is_idempotent(client, db, admin, fake_clock):
    now = fake_clock.now
    s = make_student(db)
    a = application(db, s, SupportApplicationStatus.REJECTED, 400, now)
    assert run_maintenance(now)["anonymized"] == 1
    for _ in range(3):
        fake_clock.advance(minutes=1)
        assert run_maintenance(fake_clock.now)["anonymized"] == 0
    db.expire_all()
    assert a.anonymized_at == now  # ilk işlem anı değişmez
    n = db.scalar(select(func.count()).where(AuditLog.action == "SUPPORT_APPLICATIONS_ANONYMIZED"))
    assert n == 1


def test_retention_setting_respected(client, db, admin, fake_clock):
    now = fake_clock.now
    s = make_student(db)
    a = application(db, s, SupportApplicationStatus.REJECTED, 100, now)
    r = client.patch(
        f"{A}/settings", headers=token(admin), json={"values": {"statement_retention_days": 90}}
    )
    assert r.status_code == 200, r.text
    assert run_maintenance(now)["anonymized"] == 1
    db.expire_all()
    assert a.statement is None
    # Alt sınır: 30 gün
    r = client.patch(
        f"{A}/settings", headers=token(admin), json={"values": {"statement_retention_days": 5}}
    )
    assert r.status_code == 422


def test_anonymized_application_shown_without_statement_to_admin(client, db, admin, fake_clock):
    now = fake_clock.now
    s = make_student(db)
    a = application(db, s, SupportApplicationStatus.REJECTED, 400, now)
    run_maintenance(now)
    r = client.get(f"{A}/support-applications/{a.id}", headers=token(admin))
    assert r.status_code == 200, r.text
    assert r.json()["statement"] is None and r.json()["anonymized_at"] is not None


# ------------------------------------------------------------------ hız sınırı


def test_login_rate_limited_per_ip_with_retry_after_and_single_audit(client, db):
    for _ in range(20):
        r = client.post(
            "/api/v1/auth/login",
            json={"username": "yok@example.edu.tr", "password": "Yanlis-Parola-1"},
        )
        assert r.status_code == 401
    for _ in range(3):
        r = client.post(
            "/api/v1/auth/login",
            json={"username": "yok@example.edu.tr", "password": "Yanlis-Parola-1"},
        )
        assert r.status_code == 429
        assert r.json()["code"] == "rate_limited" and int(r.headers["Retry-After"]) >= 1
    logs = db.scalars(select(AuditLog).where(AuditLog.action == "RATE_LIMITED")).all()
    assert len(logs) == 1  # engelleme dönemi başına tek kayıt
    assert logs[0].details["bucket"] == "auth_login" and logs[0].ip_address
    # Başka bir uç noktanın kovası etkilenmez
    r = client.post("/api/v1/auth/password-reset/request", json={"username": "yok@example.edu.tr"})
    assert r.status_code == 202


def test_rate_limit_blocks_even_valid_credentials(client, db):
    create_staff_user(db)
    for _ in range(20):
        client.post("/api/v1/auth/login", json={"username": "x@example.edu.tr", "password": "x"})
    r = client.post(
        "/api/v1/auth/login",
        json={"username": "gorevli@example.edu.tr", "password": STRONG_PASSWORD},
    )
    assert r.status_code == 429


def test_forwarded_for_ignored_by_default(client, db):
    """Varsayılan: X-Forwarded-For'a güvenilmez; başlığı değiştirerek sınır aşılamaz."""
    for i in range(25):
        r = client.post(
            "/api/v1/auth/login",
            headers={"X-Forwarded-For": f"10.0.0.{i}"},
            json={"username": "x@example.edu.tr", "password": "x"},
        )
    assert r.status_code == 429


def test_rate_limit_can_be_disabled(client, db, monkeypatch):
    monkeypatch.setattr(get_settings(), "rate_limit_enabled", False)
    for _ in range(25):
        r = client.post(
            "/api/v1/auth/login", json={"username": "x@example.edu.tr", "password": "x"}
        )
    assert r.status_code != 429


# ------------------------------------------------------------------ başlıklar ve denetim


def test_security_headers_present(client):
    r = client.get("/api/v1/health")
    assert r.headers["X-Content-Type-Options"] == "nosniff"
    assert r.headers["X-Frame-Options"] == "DENY"
    assert r.headers["Cache-Control"] == "no-store"


def test_suspicious_filter_in_audit_log(client, db, admin):
    for _ in range(21):
        client.post("/api/v1/auth/login", json={"username": "x@example.edu.tr", "password": "x"})
    r = client.get(f"{A}/audit-logs", params={"suspicious": "true"}, headers=token(admin))
    assert r.status_code == 200, r.text
    actions = {x["action"] for x in r.json()}
    assert actions == {"RATE_LIMITED"}
