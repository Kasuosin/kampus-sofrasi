"""Geliştirme verisi oluşturur. GERÇEK KİŞİ VERİSİ İÇERMEZ.

Kullanım (backend klasöründe, sanal ortam aktifken):
    python -m scripts.seed

- 1 yönetici ve 1 yemekhane görevlisi hesabı oluşturur (varsa dokunmaz).
- 3 ÖRNEK yemekhane (örnek servis saatleriyle) oluşturur ve görevliyi ilkine atar.
- scripts/sample_students.csv dosyasındaki SAHTE öğrenci listesini içe aktarır.
Parolalar .env'deki SEED_*_PASSWORD değerlerinden alınır; boşsa rastgele üretilip
BİR KEZ yazdırılır.
"""

import os
import secrets
from datetime import time
from pathlib import Path

from sqlalchemy import func, select

from app.core.config import BACKEND_ENV_FILE, get_settings
from app.core.database import SessionLocal
from app.core.security import hash_password
from app.models import (
    Cafeteria,
    CafeteriaServiceWindow,
    StaffAssignment,
    User,
    UserRole,
    UserStatus,
)
from app.services.registry_import import import_students_csv

SAMPLE_CSV = Path(__file__).with_name("sample_students.csv")
SAMPLE_CAFETERIAS = [
    ("Örnek Merkez Yemekhanesi", "Örnek Kampüs – Merkez Bina"),
    ("Örnek Mühendislik Yemekhanesi", "Örnek Kampüs – Mühendislik"),
    ("Örnek Sağlık Yerleşkesi Yemekhanesi", "Örnek Sağlık Yerleşkesi"),
]


def _env(name: str) -> str:
    # pydantic-settings dışındaki değişkenler: önce ortam, sonra .env dosyası
    if os.environ.get(name):
        return os.environ[name]
    env_file = BACKEND_ENV_FILE
    if env_file.exists():
        for line in env_file.read_text(encoding="utf-8").splitlines():
            if line.startswith(f"{name}="):
                return line.split("=", 1)[1].strip()
    return ""


def ensure_user(db, role: UserRole, email: str, full_name: str, password_env: str) -> User:
    email = email.lower()
    user = db.scalar(select(User).where(func.lower(User.email) == email))
    if user:
        print(f"= {role.value:<6} {email} zaten var (parola değiştirilmedi)")
        return user
    password = _env(password_env)
    generated = not password
    if generated:
        password = secrets.token_urlsafe(12)
    user = User(
        role=role,
        status=UserStatus.ACTIVE,
        email=email,
        full_name=full_name,
        password_hash=hash_password(password),
    )
    db.add(user)
    db.commit()
    note = (
        f"parola: {password}  (rastgele üretildi, bir yere not edin)"
        if generated
        else (f"parola: .env içindeki {password_env}")
    )
    print(f"+ {role.value:<6} {email}  {note}")
    return user


def main() -> None:
    settings = get_settings()
    if settings.is_production:
        raise SystemExit("Seed betiği üretim ortamında çalıştırılamaz.")

    with SessionLocal() as db:
        admin = ensure_user(
            db,
            UserRole.ADMIN,
            _env("SEED_ADMIN_EMAIL") or "admin@example.edu.tr",
            "Şimal Yaren Akdağ",
            "SEED_ADMIN_PASSWORD",
        )
        staff = ensure_user(
            db,
            UserRole.STAFF,
            _env("SEED_STAFF_EMAIL") or "gorevli@example.edu.tr",
            "Selin Ervanur Özdoğan",
            "SEED_STAFF_PASSWORD",
        )
        # ÖRNEK yemekhaneler: gerçek DEÜ yemekhane adları henüz kesinleşmedi
        first = None
        for name, location in SAMPLE_CAFETERIAS:
            cafe = db.scalar(select(Cafeteria).where(Cafeteria.name == name))
            if cafe is None:
                cafe = Cafeteria(name=name, location=location)
                db.add(cafe)
                db.flush()
                print(f"+ yemekhane {name}")
            if not cafe.service_windows:  # ÖRNEK servis saatleri (TR); yönetici değiştirebilir
                cafe.service_windows.append(
                    CafeteriaServiceWindow(label="Öğle", start_time=time(11, 30), end_time=time(14))
                )
                cafe.service_windows.append(
                    CafeteriaServiceWindow(
                        label="Akşam", start_time=time(17), end_time=time(19, 30)
                    )
                )
                print(f"+ {name}: servis saatleri 11:30-14:00, 17:00-19:30")
            first = first or cafe
        if db.get(StaffAssignment, (staff.id, first.id)) is None:
            db.add(StaffAssignment(user_id=staff.id, cafeteria_id=first.id))
            print(f"+ {staff.email} → {first.name} ataması")
        db.commit()

        result = import_students_csv(
            db,
            SAMPLE_CSV.read_bytes(),
            actor_id=admin.id,
            filename=SAMPLE_CSV.name,
            dry_run=False,
            deactivate_missing=False,
            ip=None,
        )
        if result.error_count:
            raise SystemExit(f"Örnek CSV hatalı: {result.errors}")
        print(
            f"Örnek öğrenci listesi: {result.total_rows} satır "
            f"(yeni {result.created}, güncellenen {result.updated}, değişmeyen {result.unchanged})"
        )


if __name__ == "__main__":
    main()
