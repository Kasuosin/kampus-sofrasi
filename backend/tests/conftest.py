"""Test altyapısı.

- Testler AYRI bir veritabanında (<db>_test) çalışır; geliştirme verisine dokunulmaz.
- Oturum başında test veritabanı sıfırdan oluşturulur ve Alembic migration'ları
  upgrade → downgrade → upgrade sırasıyla çalıştırılır (migration'lar da her seferinde test edilir).
- Her testten önce tüm tablolar boşaltılır.
- E-postalar gerçek gönderilmez; sahte bir "outbox"ta toplanır.
"""

import json
import os
import re
from pathlib import Path

import psycopg
import pytest
from sqlalchemy.engine import make_url

BACKEND_DIR = Path(__file__).resolve().parents[1]


def _dev_database_url() -> str:
    if os.environ.get("DATABASE_URL"):
        return os.environ["DATABASE_URL"]
    for line in (BACKEND_DIR / ".env").read_text(encoding="utf-8").splitlines():
        if line.startswith("DATABASE_URL="):
            return line.split("=", 1)[1].strip()
    raise RuntimeError("DATABASE_URL bulunamadı (backend/.env)")


_dev_url = make_url(_dev_database_url())
TEST_DB_NAME = f"{_dev_url.database}_test"
TEST_DATABASE_URL = _dev_url.set(database=TEST_DB_NAME).render_as_string(hide_password=False)

# Uygulama içe aktarılmadan ÖNCE ayarlanmalı
os.environ["DATABASE_URL"] = TEST_DATABASE_URL
os.environ["APP_ENV"] = "test"
os.environ["EMAIL_BACKEND"] = "console"
os.environ["COOKIE_SECURE"] = "false"  # TestClient http://testserver kullanır
os.environ["UNIVERSITY_EMAIL_DOMAIN"] = "ogr.deu.edu.tr"
os.environ["SCHEDULER_ENABLED"] = "false"  # testler bakım işini doğrudan, kontrollü çağırır

from alembic.config import Config  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from sqlalchemy import text  # noqa: E402

from alembic import command  # noqa: E402
from app.core.database import SessionLocal, engine  # noqa: E402
from app.core.ratelimit import limiter  # noqa: E402
from app.core.security import hash_password  # noqa: E402
from app.main import app  # noqa: E402
from app.models import StudentRegistry, User, UserRole, UserStatus  # noqa: E402
from app.services.email import get_email_sender  # noqa: E402


def _admin_conninfo() -> str:
    u = _dev_url.set(drivername="postgresql", database="postgres")
    return u.render_as_string(hide_password=False)


@pytest.fixture(scope="session", autouse=True)
def test_database():
    with psycopg.connect(_admin_conninfo(), autocommit=True, connect_timeout=10) as conn:
        conn.execute(f'DROP DATABASE IF EXISTS "{TEST_DB_NAME}" WITH (FORCE)')
        conn.execute(f'CREATE DATABASE "{TEST_DB_NAME}"')

    cfg = Config(str(BACKEND_DIR / "alembic.ini"))
    cfg.set_main_option("script_location", str(BACKEND_DIR / "alembic"))
    command.upgrade(cfg, "head")
    command.downgrade(cfg, "base")
    command.upgrade(cfg, "head")
    yield
    engine.dispose()


@pytest.fixture(autouse=True)
def reset_rate_limiter():
    """IP hız sınırı sayaçları süreç belleğindedir; testler birbirinin sayacını tüketmesin."""
    limiter.reset()
    yield
    limiter.reset()


@pytest.fixture(autouse=True)
def clean_tables():
    """Her testten önce tüm tabloları boşaltır ve sistem ayarlarını varsayılana döndürür."""
    from app.services.settings import RULES

    with engine.begin() as conn:
        tables = (
            conn.execute(
                text(
                    "SELECT tablename FROM pg_tables WHERE schemaname='public' "
                    "AND tablename <> 'alembic_version'"
                )
            )
            .scalars()
            .all()
        )
        if tables:
            conn.execute(
                text(
                    "TRUNCATE " + ", ".join(f'"{t}"' for t in tables) + " RESTART IDENTITY CASCADE"
                )
            )
        for key, rule in RULES.items():
            conn.execute(
                text("INSERT INTO system_settings (key, value) VALUES (:k, CAST(:v AS jsonb))"),
                {"k": key, "v": json.dumps(rule.default)},
            )
    yield


@pytest.fixture
def fake_clock(monkeypatch):
    """Servislerin kullandığı saati sabitler. Varsayılan: gerçek zamana yakın, saniyesi sıfır."""
    from datetime import UTC, datetime

    from tests.factories import FakeClock

    fc = FakeClock(datetime.now(UTC).replace(microsecond=0))
    monkeypatch.setattr("app.core.time.utcnow", fc)
    return fc


class Outbox:
    def __init__(self):
        self.messages: list[dict] = []

    def send(self, to: str, subject: str, body: str) -> None:
        self.messages.append({"to": to, "subject": subject, "body": body})

    def last_code(self) -> str:
        assert self.messages, "Hiç e-posta gönderilmedi"
        match = re.search(r"doğrulama kodunuz: (\d{6})", self.messages[-1]["body"])
        assert match, "Son e-postada doğrulama kodu yok"
        return match.group(1)


@pytest.fixture
def outbox():
    box = Outbox()
    app.dependency_overrides[get_email_sender] = lambda: box
    yield box
    app.dependency_overrides.pop(get_email_sender, None)


@pytest.fixture
def client(outbox):
    with TestClient(app) as c:
        yield c


@pytest.fixture
def db():
    session = SessionLocal()
    yield session
    session.close()


# ------------------------------------------------------------------ yardımcılar

STRONG_PASSWORD = "Guclu-Parola-2026"


def add_student_to_registry(
    db, student_no="9990000001", name="Ayşe Örnek", active=True, email=None
) -> StudentRegistry:
    row = StudentRegistry(
        student_no=student_no,
        full_name=name,
        university_email=email or f"s{student_no}@ogr.deu.edu.tr",
        is_active=active,
    )
    db.add(row)
    db.commit()
    return row


def create_staff_user(
    db,
    role=UserRole.STAFF,
    email="gorevli@example.edu.tr",
    password=STRONG_PASSWORD,
    status=UserStatus.ACTIVE,
) -> User:
    user = User(
        role=role,
        status=status,
        email=email.lower(),
        full_name="Test Kullanıcı",
        password_hash=hash_password(password),
    )
    db.add(user)
    db.commit()
    return user


def register_student(client, outbox, student_no="9990000001", password=STRONG_PASSWORD):
    """Kayıt + doğrulama akışını tamamlar."""
    r = client.post("/api/v1/auth/register", json={"student_no": student_no})
    assert r.status_code == 202
    code = outbox.last_code()
    r = client.post(
        "/api/v1/auth/verify-email",
        json={"student_no": student_no, "code": code, "password": password},
    )
    assert r.status_code == 201, r.text


def login(client, username, password=STRONG_PASSWORD):
    return client.post("/api/v1/auth/login", json={"username": username, "password": password})


def auth_header(token: str) -> dict:
    return {"Authorization": f"Bearer {token}"}
