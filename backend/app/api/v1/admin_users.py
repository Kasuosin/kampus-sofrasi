"""Yönetici: kullanıcılar (görevli oluşturma/düzenleme, askıya alma) ve işlem geçmişi."""

import uuid

from fastapi import APIRouter, Query, Request, status
from sqlalchemy.exc import IntegrityError

from app.core.errors import AppError
from app.deps import AdminUser, DbSession, client_ip
from app.models import User, UserRole
from app.schemas.support import (
    AdminUserOut,
    AuditLogOut,
    StaffCreate,
    StaffUpdate,
    SuspendRequest,
)
from app.services import cafeterias as cafeteria_service
from app.services import users_admin

router = APIRouter(prefix="/admin", tags=["admin-users"])


def _user_out(db, u: User) -> AdminUserOut:
    return AdminUserOut(
        id=u.id,
        role=u.role,
        status=u.status,
        display_name=u.display_name,
        email=u.contact_email,
        student_no=u.student_record.student_no if u.student_record else None,
        created_at=u.created_at,
        last_login_at=u.last_login_at,
        cafeteria_ids=sorted(cafeteria_service.assigned_cafeteria_ids(db, u.id), key=str)
        if u.role == UserRole.STAFF
        else [],
    )


@router.get("/users", response_model=list[AdminUserOut])
def list_users(
    db: DbSession,
    _: AdminUser,
    role: UserRole | None = None,
    q: str | None = Query(None, max_length=100, description="Öğrenci no, ad veya e-posta"),
):
    return [_user_out(db, u) for u in users_admin.list_users(db, role, q)]


@router.post("/staff", status_code=status.HTTP_201_CREATED, response_model=AdminUserOut)
def create_staff(body: StaffCreate, request: Request, db: DbSession, admin: AdminUser):
    """Görevli hesabı oluşturur. Görevli parolasını "Parolamı unuttum" ile kendisi belirler."""
    user = users_admin.create_staff(db, admin, body.full_name, str(body.email), client_ip(request))
    for cid in body.cafeteria_ids:
        cafeteria_service.assign_staff(db, cid, user.id, admin.id, client_ip(request))
    return _user_out(db, user)


@router.patch("/staff/{user_id}", response_model=AdminUserOut)
def update_staff(
    user_id: uuid.UUID, body: StaffUpdate, request: Request, db: DbSession, admin: AdminUser
):
    changes = {
        k: (str(v) if k == "email" else v)
        for k, v in body.model_dump(exclude_unset=True).items()
        if v is not None
    }
    if not changes:
        raise AppError(400, "no_changes", "Değiştirilecek alan belirtilmedi.")
    try:
        user = users_admin.update_staff(db, admin, user_id, changes, client_ip(request))
    except IntegrityError as exc:
        db.rollback()
        raise AppError(409, "email_taken", "Bu e-posta adresiyle bir hesap zaten var.") from exc
    return _user_out(db, user)


@router.post("/users/{user_id}/suspend", response_model=AdminUserOut)
def suspend(
    user_id: uuid.UUID, body: SuspendRequest, request: Request, db: DbSession, admin: AdminUser
):
    """Hesabı askıya alır; kullanıcının tüm oturumları anında sonlanır."""
    return _user_out(db, users_admin.suspend(db, admin, user_id, body.reason, client_ip(request)))


@router.post("/users/{user_id}/activate", response_model=AdminUserOut)
def activate(user_id: uuid.UUID, request: Request, db: DbSession, admin: AdminUser):
    return _user_out(db, users_admin.activate(db, admin, user_id, client_ip(request)))


def _logs(rows) -> list[AuditLogOut]:
    return [
        AuditLogOut(
            id=log.id,
            created_at=log.created_at,
            action=log.action,
            actor_id=log.actor_id,
            actor_name=name,
            entity_type=log.entity_type,
            entity_id=log.entity_id,
            details=log.details,
        )
        for log, name in rows
    ]


@router.get("/users/{user_id}/audit-logs", response_model=list[AuditLogOut])
def user_audit_logs(
    user_id: uuid.UUID,
    db: DbSession,
    _: AdminUser,
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    """Kullanıcının yaptığı ve kullanıcı üzerinde yapılan işlemler."""
    return _logs(users_admin.audit_logs(db, user_id=user_id, limit=limit, offset=offset))


@router.get("/audit-logs", response_model=list[AuditLogOut])
def all_audit_logs(
    db: DbSession,
    _: AdminUser,
    action: str | None = Query(None, max_length=64),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    return _logs(users_admin.audit_logs(db, action=action, limit=limit, offset=offset))
