"""Öğrenci kaydı, e-posta doğrulama, parola sıfırlama, giriş ve oturum iş kuralları.

Güvenlik tasarımı (dok. §6.3, §10.3):
- Kayıt ve parola sıfırlama istekleri her durumda AYNI yanıtı verir: numaranın/hesabın var olup
  olmadığı dışarıdan anlaşılmaz.
- Parola, kayıt isteğinde değil, e-posta kodu doğrulanırken belirlenir. Böylece hesabı yalnızca
  üniversite e-postasına erişimi olan kişi oluşturabilir.
- Giriş hatalarında hesabın var olup olmadığı belli edilmez; art arda hatalı denemede hesap geçici
  olarak kilitlenir.
- Parola sıfırlanınca tüm refresh token'lar iptal edilir ve token_version artırılır: eski access
  token'lar da süreleri dolmadan geçersizleşir.
- Kod kuralları (süre, deneme, yeniden gönderme) iki akışta ortaktır: services/verification.py
"""

import logging
from dataclasses import dataclass
from datetime import timedelta

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.errors import AppError
from app.core.security import (
    create_access_token,
    generate_opaque_token,
    hash_password,
    sha256_hex,
    verify_password,
)
from app.core.time import utcnow
from app.models import (
    RefreshToken,
    RevokeReason,
    StudentRegistry,
    User,
    UserRole,
    UserStatus,
    VerificationPurpose,
)
from app.services import audit, verification
from app.services.email import (
    EmailSender,
    already_registered_email,
    password_changed_email,
    password_reset_email,
    verification_email,
)
from app.services.verification import Subject, invalid_code

logger = logging.getLogger("app.auth")

# Aynı anda açılan sekmelerin yenileme yarışı için tolerans (bkz. refresh_session)
ROTATION_GRACE = timedelta(seconds=30)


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


def _send(sender: EmailSender, to: str, subject: str, body: str) -> None:
    try:
        sender.send(to, subject, body)
    except Exception as exc:  # noqa: BLE001 - altyapı hatası kullanıcıya genel mesajla iletilir
        logger.exception("E-posta gönderilemedi")
        raise AppError(
            503, "email_unavailable", "E-posta şu anda gönderilemiyor. Lütfen daha sonra deneyin."
        ) from exc


def _check_password_policy(user_or_registry_student_no: str | None, password: str) -> None:
    if user_or_registry_student_no and user_or_registry_student_no in password:
        raise AppError(422, "weak_password", "Parola öğrenci numaranızı içermemelidir.")


# --------------------------------------------------------------------------------------------
# Kayıt ve e-posta doğrulama
# --------------------------------------------------------------------------------------------


def request_registration(db: Session, sender: EmailSender, student_no: str, ip: str | None) -> None:
    """Listede kayıtlı ve aktif öğrenciye doğrulama kodu gönderir. Her durumda sessizce döner."""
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
    subject = Subject(registry_id=registry.id)
    if verification.is_rate_limited(db, subject, now):
        db.rollback()
        return

    to = registry.university_email
    if db.scalar(select(User.id).where(User.registry_id == registry.id)) is not None:
        # Hesap zaten var: kod üretilmez, öğrenci bilgilendirilir
        verification.record_notice(db, subject, VerificationPurpose.REGISTER, now)
        db.commit()
        _send(sender, to, *already_registered_email())
        return

    code = verification.issue(db, subject, VerificationPurpose.REGISTER, now)
    audit.record(
        db,
        "VERIFICATION_CODE_SENT",
        entity_type="student_registry",
        entity_id=registry.id,
        ip_address=ip,
    )
    db.commit()
    _send(sender, to, *verification_email(code, get_settings().verification_code_minutes))


def complete_registration(
    db: Session, student_no: str, code: str, password: str, ip: str | None
) -> User:
    """Kodu doğrular, parolayı belirler ve öğrenci hesabını AKTİF olarak oluşturur."""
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

    verification.consume(
        db, Subject(registry_id=registry.id), VerificationPurpose.REGISTER, code, now, ip
    )
    try:
        _check_password_policy(registry.student_no, password)
    except AppError:
        db.rollback()  # kod tüketilmez; öğrenci yeni parolayla tekrar deneyebilir
        raise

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
# Parola sıfırlama
# --------------------------------------------------------------------------------------------


def request_password_reset(db: Session, sender: EmailSender, username: str, ip: str | None) -> None:
    """Hesap varsa ve kullanılabilir durumdaysa kayıtlı e-postaya kod gönderir. Her durumda sessiz.

    Öğrenci: listede kayıtlı üniversite e-postası; görevli/yönetici: hesap e-postası.
    """
    now = utcnow()
    user = _find_user_for_login(db, username)
    if user is None:
        db.rollback()
        return
    try:
        ensure_user_can_act(user)  # askıdaki/pasif hesaba sıfırlama kodu gönderilmez
    except AppError:
        db.rollback()
        return
    subject = Subject(user_id=user.id)
    if verification.is_rate_limited(db, subject, now):
        db.rollback()
        return

    code = verification.issue(db, subject, VerificationPurpose.PASSWORD_RESET, now)
    audit.record(
        db, "PASSWORD_RESET_REQUESTED", entity_type="user", entity_id=user.id, ip_address=ip
    )
    to = user.contact_email
    db.commit()
    _send(sender, to, *password_reset_email(code, get_settings().verification_code_minutes))


def complete_password_reset(
    db: Session, sender: EmailSender, username: str, code: str, new_password: str, ip: str | None
) -> None:
    now = utcnow()
    user = _find_user_for_login(db, username)
    if user is None:
        db.rollback()
        raise invalid_code()
    try:
        ensure_user_can_act(user)
    except AppError:
        db.rollback()
        raise invalid_code() from None

    verification.consume(
        db, Subject(user_id=user.id), VerificationPurpose.PASSWORD_RESET, code, now, ip
    )
    try:
        _check_password_policy(
            user.student_record.student_no if user.student_record else None, new_password
        )
    except AppError:
        db.rollback()
        raise

    user.password_hash = hash_password(new_password)
    user.token_version += 1  # eski access token'lar hemen geçersiz
    user.failed_login_attempts = 0
    user.locked_until = None  # e-posta sahipliği kanıtlandı: kilit kaldırılır
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=now, revoked_reason=RevokeReason.PASSWORD_RESET)
    )
    audit.record(
        db,
        "PASSWORD_RESET_COMPLETED",
        actor_id=user.id,
        entity_type="user",
        entity_id=user.id,
        ip_address=ip,
    )
    to = user.contact_email
    db.commit()

    # Bilgilendirme e-postası: parola zaten değişti, gönderim hatası işlemi geri almaz
    try:
        sender.send(to, *password_changed_email())
    except Exception:  # noqa: BLE001
        logger.exception("Parola değişikliği bildirimi gönderilemedi")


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
            f"Çok fazla hatalı giriş denemesi. Lütfen {minutes} dakika sonra tekrar deneyin "
            "veya parolanızı sıfırlayın.",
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
    access, expires_in = create_access_token(user.id, user.role.value, user.token_version)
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
        if token.revoked_reason in (RevokeReason.ROTATED, RevokeReason.REUSE_DETECTED):
            # Daha önce kullanılmış token: çalınmış olabilir → kullanıcının tüm oturumlarını kapat
            db.execute(
                update(RefreshToken)
                .where(RefreshToken.user_id == token.user_id, RefreshToken.revoked_at.is_(None))
                .values(revoked_at=now, revoked_reason=RevokeReason.REUSE_DETECTED)
            )
            audit.record(
                db,
                "REFRESH_TOKEN_REUSE",
                entity_type="user",
                entity_id=token.user_id,
                ip_address=ip,
            )
            db.commit()
        else:
            db.rollback()  # çıkış/parola sıfırlama ile iptal edilmiş token: yalnızca reddedilir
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
