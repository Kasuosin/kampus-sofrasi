"""Yönetici: kullanıcı yönetimi ve işlem geçmişi.

- Görevli hesabı rastgele ve kimsenin bilmediği bir parolayla oluşturulur. Görevli ilk girişten önce
  "Parolamı unuttum" akışıyla (e-postasına gelen kodla) parolasını kendisi belirler. Böylece parola
  yöneticide veya herhangi bir kanalda düz metin dolaşmaz.
- Askıya alma: kullanıcının tüm oturumları anında sonlandırılır (refresh token iptali +
  token_version). Yönetici hesapları ve yöneticinin kendisi askıya alınamaz.
"""

import secrets
import uuid

from sqlalchemy import func, or_, select, update
from sqlalchemy.orm import Session

from app.core import time as clock
from app.core.errors import AppError
from app.core.security import hash_password
from app.models import (
    AuditLog,
    RefreshToken,
    RevokeReason,
    StudentRegistry,
    User,
    UserRole,
    UserStatus,
)
from app.services import audit

# Kötüye kullanım belirtisi sayılan işlemler (yönetici "şüpheli işlemler" filtresi)
SUSPICIOUS_ACTIONS = (
    "RATE_LIMITED",
    "LOGIN_LOCKED",
    "REFRESH_TOKEN_REUSE",
    "SUSPICIOUS_QR_SCANNING",
    "RESTRICTION_APPLIED",
)


def list_users(
    db: Session, role: UserRole | None, q: str | None, limit: int = 100, offset: int = 0
) -> list[User]:
    stmt = select(User).outerjoin(StudentRegistry, StudentRegistry.id == User.registry_id)
    if role is not None:
        stmt = stmt.where(User.role == role)
    if q:
        # LIKE joker karakterleri (%, _) kullanıcı girdisinde düz metin olarak aranır
        term = q.strip().lower().replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
        like = f"%{term}%"
        stmt = stmt.where(
            or_(
                func.lower(StudentRegistry.student_no).like(like, escape="\\"),
                func.lower(StudentRegistry.full_name).like(like, escape="\\"),
                func.lower(User.full_name).like(like, escape="\\"),
                func.lower(User.email).like(like, escape="\\"),
            )
        )
    stmt = stmt.order_by(User.created_at.desc(), User.id).limit(limit).offset(offset)
    return list(db.scalars(stmt).all())


def _email_taken(db: Session, email: str, exclude: uuid.UUID | None = None) -> bool:
    stmt = select(User.id).where(func.lower(User.email) == email.lower())
    if exclude:
        stmt = stmt.where(User.id != exclude)
    return db.scalar(stmt) is not None


def create_staff(db: Session, admin: User, full_name: str, email: str, ip: str | None) -> User:
    email = email.strip().lower()
    if _email_taken(db, email):
        raise AppError(409, "email_taken", "Bu e-posta adresiyle bir hesap zaten var.")
    user = User(
        role=UserRole.STAFF,
        status=UserStatus.ACTIVE,
        email=email,
        full_name=full_name,
        # Kimsenin bilmediği parola: görevli "Parolamı unuttum" ile kendi parolasını belirler
        password_hash=hash_password(secrets.token_urlsafe(32)),
    )
    db.add(user)
    db.flush()
    audit.record(
        db, "STAFF_CREATED", actor_id=admin.id, entity_type="user", entity_id=user.id, ip_address=ip
    )
    db.commit()
    return user


def update_staff(
    db: Session, admin: User, user_id: uuid.UUID, changes: dict, ip: str | None
) -> User:
    user = db.get(User, user_id)
    if user is None or user.role != UserRole.STAFF:
        raise AppError(404, "staff_not_found", "Görevli bulunamadı.")
    if "email" in changes:
        changes["email"] = changes["email"].strip().lower()
        if _email_taken(db, changes["email"], exclude=user.id):
            raise AppError(409, "email_taken", "Bu e-posta adresiyle bir hesap zaten var.")
    for field, value in changes.items():
        setattr(user, field, value)
    audit.record(
        db,
        "STAFF_UPDATED",
        actor_id=admin.id,
        entity_type="user",
        entity_id=user.id,
        details={"fields": sorted(changes)},
        ip_address=ip,
    )
    db.commit()
    return user


def _end_sessions(db: Session, user: User) -> None:
    user.token_version += 1
    db.execute(
        update(RefreshToken)
        .where(RefreshToken.user_id == user.id, RefreshToken.revoked_at.is_(None))
        .values(revoked_at=clock.utcnow(), revoked_reason=RevokeReason.LOGOUT)
    )


def suspend(db: Session, admin: User, user_id: uuid.UUID, reason: str, ip: str | None) -> User:
    user = db.scalar(select(User).where(User.id == user_id).with_for_update(of=User))
    if user is None:
        db.rollback()
        raise AppError(404, "user_not_found", "Kullanıcı bulunamadı.")
    if user.role == UserRole.ADMIN or user.id == admin.id:
        db.rollback()
        raise AppError(403, "cannot_suspend_admin", "Yönetici hesapları askıya alınamaz.")
    if user.status == UserStatus.SUSPENDED:
        db.rollback()
        raise AppError(409, "already_suspended", "Hesap zaten askıda.")
    user.status = UserStatus.SUSPENDED
    _end_sessions(db, user)
    audit.record(
        db,
        "USER_SUSPENDED",
        actor_id=admin.id,
        entity_type="user",
        entity_id=user.id,
        details={"reason": reason},
        ip_address=ip,
    )
    db.commit()
    return user


def activate(db: Session, admin: User, user_id: uuid.UUID, ip: str | None) -> User:
    user = db.scalar(select(User).where(User.id == user_id).with_for_update(of=User))
    if user is None:
        db.rollback()
        raise AppError(404, "user_not_found", "Kullanıcı bulunamadı.")
    if user.status != UserStatus.SUSPENDED:
        db.rollback()
        raise AppError(409, "not_suspended", "Hesap askıda değil.")
    user.status = UserStatus.ACTIVE
    user.failed_login_attempts = 0
    user.locked_until = None
    audit.record(
        db,
        "USER_ACTIVATED",
        actor_id=admin.id,
        entity_type="user",
        entity_id=user.id,
        ip_address=ip,
    )
    db.commit()
    return user


def audit_logs(
    db: Session,
    *,
    user_id: uuid.UUID | None = None,
    action: str | None = None,
    suspicious: bool = False,
    limit: int = 100,
    offset: int = 0,
) -> list[tuple[AuditLog, str | None]]:
    """İşlem kayıtları + işlemi yapanın görünen adı. user_id verilirse o kullanıcının yaptığı VE
    o kullanıcı üzerinde yapılan işlemler."""
    actor_name = func.coalesce(User.full_name, StudentRegistry.full_name)
    stmt = (
        select(AuditLog, actor_name)
        .outerjoin(User, User.id == AuditLog.actor_id)
        .outerjoin(StudentRegistry, StudentRegistry.id == User.registry_id)
        .order_by(AuditLog.created_at.desc(), AuditLog.id.desc())
        .limit(limit)
        .offset(offset)
    )
    if user_id is not None:
        stmt = stmt.where(
            or_(
                AuditLog.actor_id == user_id,
                (AuditLog.entity_type == "user") & (AuditLog.entity_id == str(user_id)),
            )
        )
    if action:
        stmt = stmt.where(AuditLog.action == action)
    if suspicious:
        stmt = stmt.where(AuditLog.action.in_(SUSPICIOUS_ACTIONS))
    return [(log, name) for log, name in db.execute(stmt).all()]
