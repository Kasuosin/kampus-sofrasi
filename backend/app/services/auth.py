"""Öğrenci kaydı, e-posta doğrulama, giriş ve oturum (refresh token) iş kuralları.

Güvenlik tasarımı (dok. §6.3, §10.3):
- Kayıt isteği her durumda AYNI yanıtı verir: öğrenci numarasının listede olup olmadığı dışarıdan
  anlaşılmaz (numara taraması engellenir).
- Parola, kayıt isteğinde değil, e-posta kodu doğrulanırken belirlenir. Böylece hesabı yalnızca
  üniversite e-postasına erişimi olan kişi oluşturabilir; başkasının numarasıyla önceden kayıt olup
  parola belirlemek mümkün değildir.
- Giriş hatalarında hesabın var olup olmadığı belli edilmez; art arda hatalı denemede hesap geçici
  olarak kilitlenir.
"""

import logging
import uuid
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import (
    constant_time_equals,
    create_access_token,
    generate_opaque_token,
    generate_verification_code,
    hash_password,
    hash_verification_code,
    sha256_hex,
    verify_password,
)
from app.core.time import utcnow
from app.models import (
    EmailVerification,
    RefreshToken,
    RevokeReason,
    StudentRegistry,
    User,
    UserRole,
    UserStatus,
    VerificationPurpose,
)
from app.services import audit
from app.services.email import EmailSender, already_registered_email, verification_email

logger = logging.getLogger("app.auth")

# Aynı anda açılan sekmelerin yenileme yarışı için tolerans (bkz. refresh_session)
ROTATION_GRACE = timedelta(seconds=30)


def invalid_code() -> AppError:
    return AppError(400, "invalid_code", "Doğrulama kodu geçersiz veya süresi dolmuş.")


def invalid_credentials() -> AppError:
    return AppError(401, "invalid_credentials", "Öğrenci numarası/e-posta veya parola hatalı.")


def invalid_session() -> AppError:
    return AppError(401, "invalid_session", "Oturumunuz sona erdi. Lütfen tekrar giriş yapın.")


@dataclass
class IssuedTokens:
    user: User
    access_token: str
    expires_in: int
    refresh_token: str


def normalize_student_no(value: str) -> str:
    return value.strip()


def _code_scope(registry_id: uuid.UUID, purpose: VerificationPurpose) -> str:
    return f"{registry_id}:{purpose.value}"


# --------------------------------------------------------------------------------------------
# Kayıt ve e-posta doğrulama
# --------------------------------------------------------------------------------------------


def request_registration(db: Session, sender: EmailSender, student_no: str, ip: str | None) -> None:
    """Listede kayıtlı ve aktif öğrenciye doğrulama kodu gönderir. Her durumda sessizce döner."""
    settings = get_settings()
    now = utcnow()

    # Aynı öğrenci için eşzamanlı istekleri sıraya sokmak için satır kilidi
    registry = db.scalar(
        select(StudentRegistry)
        .where(StudentRegistry.student_no == normalize_student_no(student_no))
        .with_for_update()
    )
    if registry is None or not registry.is_active:
        db.rollback()
        return

    # Hız sınırı: son koddan bu yana bekleme süresi ve saatlik üst sınır
    recent = db.scalars(
        select(EmailVerification.created_at).where(
            EmailVerification.registry_id == registry.id,
            EmailVerification.created_at > now - timedelta(hours=1),
        )
    ).all()
    if len(recent) >= settings.verification_max_per_hour or any(
        c > now - timedelta(seconds=settings.verification_resend_seconds) for c in recent
    ):
        db.rollback()
        return

    existing_user = db.scalar(select(User.id).where(User.registry_id == registry.id))

    if existing_user is not None:
        # Hesap zaten var: kod üretilmez, öğrenci bilgilendirilir. Hız sınırına dahil olsun diye
        # tüketilmiş bir kayıt bırakılır.
        db.add(
            EmailVerification(
                registry_id=registry.id,
                purpose=VerificationPurpose.REGISTER,
                code_hash="-",
                expires_at=now,
                consumed_at=now,
            )
        )
        subject, body = already_registered_email()
        to = registry.university_email
        db.commit()
        _send(sender, to, subject, body)
        return

    # Önceki kullanılmamış kodlar geçersiz kılınır: yalnızca en son kod geçerlidir
    db.execute(
        update(EmailVerification)
        .where(
            EmailVerification.registry_id == registry.id,
            EmailVerification.purpose == VerificationPurpose.REGISTER,
            EmailVerification.consumed_at.is_(None),
        )
        .values(consumed_at=now)
    )
    code = generate_verification_code()
    db.add(
        EmailVerification(
            registry_id=registry.id,
            purpose=VerificationPurpose.REGISTER,
            code_hash=hash_verification_code(
                code, _code_scope(registry.id, VerificationPurpose.REGISTER)
            ),
            expires_at=now + timedelta(minutes=settings.verification_code_minutes),
        )
    )
    audit.record(
        db,
        "VERIFICATION_CODE_SENT",
        entity_type="student_registry",
        entity_id=registry.id,
        ip_address=ip,
    )
    to = registry.university_email
    db.commit()

    subject, body = verification_email(code, settings.verification_code_minutes)
    _send(sender, to, subject, body)


def _send(sender: EmailSender, to: str, subject: str, body: str) -> None:
    try:
        sender.send(to, subject, body)
    except Exception as exc:  # noqa: BLE001 - altyapı hatası kullanıcıya genel mesajla iletilir
        logger.exception("E-posta gönderilemedi")
        raise AppError(
            503, "email_unavailable", "E-posta şu anda gönderilemiyor. Lütfen daha sonra deneyin."
        ) from exc


def complete_registration(
    db: Session, student_no: str, code: str, password: str, ip: str | None
) -> User:
    """Kodu doğrular, parolayı belirler ve öğrenci hesabını AKTİF olarak oluşturur."""
    settings = get_settings()
    now = utcnow()

    registry = db.scalar(
        select(StudentRegistry)
        .where(StudentRegistry.student_no == normalize_student_no(student_no))
        .with_for_update()
    )
    if registry is None or not registry.is_active:
        db.rollback()
        raise invalid_code()
    if db.scalar(select(User.id).where(User.registry_id == registry.id)) is not None:
        db.rollback()
        raise invalid_code()

    verification = db.scalar(
        select(EmailVerification)
        .where(
            EmailVerification.registry_id == registry.id,
            EmailVerification.purpose == VerificationPurpose.REGISTER,
            EmailVerification.consumed_at.is_(None),
        )
        .order_by(EmailVerification.created_at.desc())
        .limit(1)
        .with_for_update()
    )
    if verification is None or verification.expires_at <= now:
        db.rollback()
        raise invalid_code()

    expected = hash_verification_code(code, _code_scope(registry.id, VerificationPurpose.REGISTER))
    if not constant_time_equals(expected, verification.code_hash):
        verification.attempts += 1
        too_many = verification.attempts >= settings.verification_max_attempts
        if too_many:
            verification.consumed_at = now
        audit.record(
            db,
            "VERIFICATION_FAILED",
            entity_type="student_registry",
            entity_id=registry.id,
            details={"attempts": verification.attempts, "invalidated": too_many},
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

    if registry.student_no in password:
        db.rollback()
        raise AppError(422, "weak_password", "Parola öğrenci numaranızı içermemelidir.")

    verification.consumed_at = now
    user = User(
        role=UserRole.STUDENT,
        status=UserStatus.ACTIVE,
        registry_id=registry.id,
        password_hash=hash_password(password),
        email_verified_at=now,
    )
    db.add(user)
    db.flush()
    audit.record(
        db,
        "ACCOUNT_ACTIVATED",
        actor_id=user.id,
        entity_type="user",
        entity_id=user.id,
        ip_address=ip,
    )
    db.commit()
    return user


# --------------------------------------------------------------------------------------------
# Giriş ve oturum
# --------------------------------------------------------------------------------------------


def _find_user_for_login(db: Session, username: str) -> User | None:
    username = username.strip()
    if "@" in username:
        stmt = select(User).where(func.lower(User.email) == username.lower())
    else:
        stmt = (
            select(User)
            .join(StudentRegistry, User.registry_id == StudentRegistry.id)
            .where(StudentRegistry.student_no == username)
        )
    return db.scalar(stmt.with_for_update(of=User))


def ensure_user_can_act(user: User) -> None:
    """Hesap durumu kontrolü: her istekte ve her girişte uygulanır."""
    if user.status == UserStatus.SUSPENDED:
        raise AppError(403, "account_suspended", "Hesabınız askıya alınmıştır.")
    if user.status != UserStatus.ACTIVE:
        raise AppError(403, "account_disabled", "Hesabınız devre dışıdır.")
    if user.role == UserRole.STUDENT and (
        user.student_record is None or not user.student_record.is_active
    ):
        raise AppError(
            403,
            "student_inactive",
            "Öğrenci kaydınız aktif değil. Lütfen yönetimle iletişime geçin.",
        )


def login(db: Session, username: str, password: str, ip: str | None) -> IssuedTokens:
    settings = get_settings()
    now = utcnow()
    user = _find_user_for_login(db, username)

    if user is None:
        verify_password(password, None)  # zamanlama farkını gizle
        audit.record(db, "LOGIN_FAILED", details={"reason": "unknown_user"}, ip_address=ip)
        db.commit()
        raise invalid_credentials()

    if user.locked_until and user.locked_until > now:
        db.rollback()
        minutes = max(1, int((user.locked_until - now).total_seconds() // 60) + 1)
        raise AppError(
            429,
            "account_locked",
            f"Çok fazla hatalı giriş denemesi. Lütfen {minutes} dakika sonra tekrar deneyin.",
        )

    if not verify_password(password, user.password_hash):
        user.failed_login_attempts += 1
        locked = user.failed_login_attempts >= settings.max_failed_logins
        if locked:
            user.locked_until = now + timedelta(minutes=settings.lockout_minutes)
            user.failed_login_attempts = 0
        audit.record(
            db,
            "LOGIN_LOCKED" if locked else "LOGIN_FAILED",
            entity_type="user",
            entity_id=user.id,
            ip_address=ip,
        )
        db.commit()
        raise invalid_credentials()

    # Parola doğru: hesap durumu ancak şimdi açıklanır
    try:
        ensure_user_can_act(user)
    except AppError:
        db.rollback()
        raise

    user.failed_login_attempts = 0
    user.locked_until = None
    user.last_login_at = now
    audit.record(
        db, "LOGIN_SUCCESS", actor_id=user.id, entity_type="user", entity_id=user.id, ip_address=ip
    )
    tokens = _issue_tokens(db, user)
    db.commit()
    return tokens


def _issue_tokens(db: Session, user: User) -> IssuedTokens:
    settings = get_settings()
    raw = generate_opaque_token()
    db.add(
        RefreshToken(
            user_id=user.id,
            token_hash=sha256_hex(raw),
            expires_at=utcnow() + timedelta(days=settings.refresh_token_days),
        )
    )
    access, expires_in = create_access_token(user.id, user.role.value)
    return IssuedTokens(user=user, access_token=access, expires_in=expires_in, refresh_token=raw)


def refresh_session(db: Session, raw_token: str | None, ip: str | None) -> IssuedTokens:
    """Refresh token'ı döndürür (rotation).

    Daha önce kullanılmış bir token tekrar gelirse kullanıcının tüm oturumları kapatılır.
    İstisna: Az önce (ROTATION_GRACE içinde) döndürülmüş token tekrar gelirse bu, aynı anda açılan
    iki sekmenin yarışıdır; yeni token VERİLMEZ ama oturumlar da kapatılmaz.
    """
    if not raw_token:
        raise invalid_session()
    now = utcnow()
    token = db.scalar(
        select(RefreshToken)
        .where(RefreshToken.token_hash == sha256_hex(raw_token))
        .with_for_update()
    )
    if token is None:
        db.rollback()
        raise invalid_session()

    if token.revoked_at is not None:
        if (
            token.revoked_reason == RevokeReason.ROTATED
            and now - token.revoked_at <= ROTATION_GRACE
        ):
            db.rollback()
            raise AppError(
                401, "refresh_race", "Oturum başka bir sekmede yenilendi. Lütfen tekrar deneyin."
            )
        # Daha önce kullanılmış/iptal edilmiş token: çalınmış olabilir →
        # kullanıcının tüm oturumlarını kapat
        db.execute(
            update(RefreshToken)
            .where(RefreshToken.user_id == token.user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=now, revoked_reason=RevokeReason.REUSE_DETECTED)
        )
        audit.record(
            db, "REFRESH_TOKEN_REUSE", entity_type="user", entity_id=token.user_id, ip_address=ip
        )
        db.commit()
        raise invalid_session()

    if token.expires_at <= now:
        db.rollback()
        raise invalid_session()

    user = db.get(User, token.user_id)
    try:
        ensure_user_can_act(user)
    except AppError:
        db.rollback()
        raise

    token.revoked_at = now
    token.revoked_reason = RevokeReason.ROTATED
    tokens = _issue_tokens(db, user)
    db.commit()
    return tokens


def logout(db: Session, raw_token: str | None) -> None:
    if not raw_token:
        return
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.token_hash == sha256_hex(raw_token), RefreshToken.revoked_at.is_(None))
        .values(revoked_at=utcnow(), revoked_reason=RevokeReason.LOGOUT)
    )
    db.commit()
