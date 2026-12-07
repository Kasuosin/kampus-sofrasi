"""E-posta doğrulama kodlarının ortak kuralları (kayıt ve parola sıfırlama).

Her iki akış da AYNI kuralları kullanır (dok. §6.3):
- 6 haneli kriptografik rastgele kod, HMAC-SHA256 ile saklanır
- verification_code_minutes (10 dk) geçerlilik, verification_max_attempts (5) hatalı deneme
- verification_resend_seconds (60 sn) bekleme, verification_max_per_hour (5) saatlik üst sınır
- Yeni kod istenince aynı amaçlı önceki kodlar geçersiz olur

Kod "konu"su: kayıt için öğrenci listesi satırı (registry_id),
parola sıfırlama için hesap (user_id).
"""

import uuid
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import (
    constant_time_equals,
    generate_verification_code,
    hash_verification_code,
)
from app.models import EmailVerification, VerificationPurpose
from app.services import audit


@dataclass(frozen=True)
class Subject:
    registry_id: uuid.UUID | None = None
    user_id: uuid.UUID | None = None

    def where(self):
        if self.registry_id is not None:
            return EmailVerification.registry_id == self.registry_id
        return EmailVerification.user_id == self.user_id

    def scope(self, purpose: VerificationPurpose) -> str:
        if self.registry_id is not None:
            return f"{self.registry_id}:{purpose.value}"
        return f"user:{self.user_id}:{purpose.value}"

    @property
    def audit_entity(self) -> tuple[str, uuid.UUID]:
        if self.registry_id is not None:
            return "student_registry", self.registry_id
        return "user", self.user_id


def invalid_code() -> AppError:
    return AppError(400, "invalid_code", "Doğrulama kodu geçersiz veya süresi dolmuş.")


def is_rate_limited(db: Session, subject: Subject, now: datetime) -> bool:
    """Konu başına (tüm amaçlar birlikte) 60 sn bekleme ve saatte en fazla 5 kod."""
    s = get_settings()
    recent = db.scalars(
        select(EmailVerification.created_at).where(
            subject.where(), EmailVerification.created_at > now - timedelta(hours=1)
        )
    ).all()
    return len(recent) >= s.verification_max_per_hour or any(
        c > now - timedelta(seconds=s.verification_resend_seconds) for c in recent
    )


def record_notice(db: Session, subject: Subject, purpose: VerificationPurpose, now: datetime):
    """Kod içermeyen bilgilendirme e-postası da hız sınırına dahil olsun diye iz bırakır."""
    db.add(
        EmailVerification(
            registry_id=subject.registry_id,
            user_id=subject.user_id,
            purpose=purpose,
            code_hash="-",
            expires_at=now,
            consumed_at=now,
        )
    )


def issue(db: Session, subject: Subject, purpose: VerificationPurpose, now: datetime) -> str:
    """Yeni kod üretir ve kaydeder (commit etmez). Aynı amaçlı önceki kodlar geçersizleşir."""
    db.execute(
        update(EmailVerification)
        .where(
            subject.where(),
            EmailVerification.purpose == purpose,
            EmailVerification.consumed_at.is_(None),
        )
        .values(consumed_at=now)
    )
    code = generate_verification_code()
    db.add(
        EmailVerification(
            registry_id=subject.registry_id,
            user_id=subject.user_id,
            purpose=purpose,
            code_hash=hash_verification_code(code, subject.scope(purpose)),
            expires_at=now + timedelta(minutes=get_settings().verification_code_minutes),
        )
    )
    return code


def consume(
    db: Session,
    subject: Subject,
    purpose: VerificationPurpose,
    code: str,
    now: datetime,
    ip: str | None,
) -> None:
    """Kodu doğrular ve tüketir (commit etmez).

    Hatalı denemede deneme sayısı KALICI olarak artırılır (commit edilir) ve hata fırlatılır.
    """
    verification = db.scalar(
        select(EmailVerification)
        .where(
            subject.where(),
            EmailVerification.purpose == purpose,
            EmailVerification.consumed_at.is_(None),
        )
        .order_by(EmailVerification.created_at.desc())
        .limit(1)
        .with_for_update()
    )
    if verification is None or verification.expires_at <= now:
        db.rollback()
        raise invalid_code()

    expected = hash_verification_code(code, subject.scope(purpose))
    if not constant_time_equals(expected, verification.code_hash):
        verification.attempts += 1
        too_many = verification.attempts >= get_settings().verification_max_attempts
        if too_many:
            verification.consumed_at = now
        entity_type, entity_id = subject.audit_entity
        audit.record(
            db,
            "VERIFICATION_FAILED",
            entity_type=entity_type,
            entity_id=entity_id,
            details={
                "purpose": purpose.value,
                "attempts": verification.attempts,
                "invalidated": too_many,
            },
            ip_address=ip,
        )
        db.commit()
        if too_many:
            raise AppError(
                400,
                "too_many_attempts",
                "Çok fazla hatalı deneme yapıldı. Lütfen yeni bir doğrulama kodu isteyin.",
            )
        raise invalid_code()

    verification.consumed_at = now
