"""Yönetici: kullanıcılar (görevli oluşturma/düzenleme, askıya alma) ve işlem geçmişi."""

import uuid

from fastapi import APIRouter, Query, Request, status
from sqlalchemy.exc import IntegrityError

from app.core import time as clock
from app.core.errors import AppError
from app.deps import AdminUser, DbSession, client_ip
from app.models import User, UserRole
from app.schemas.support import (
    AdminNoShowItem,
    AdminNoShowOut,
    AdminRestrictionItem,
    AdminUserOut,
    AuditLogOut,
    NoteRequest,
    StaffCreate,
    StaffUpdate,
    SuspendRequest,
)
from app.services import abuse, users_admin
from app.services import cafeterias as cafeteria_service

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
    limit: int = Query(100, ge=1, le=200),
    offset: int = Query(0, ge=0),
):
    """Kullanıcı listesi ve arama (rol, öğrenci no, ad, e-posta; sayfalı)."""
    return [_user_out(db, u) for u in users_admin.list_users(db, role, q, limit, offset)]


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
    """Görevlinin adını ve e-postasını günceller."""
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
    """Askıya alınmış kullanıcıyı yeniden etkinleştirir."""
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
    suspicious: bool = Query(False, description="Yalnızca şüpheli işlemler"),
    limit: int = Query(100, ge=1, le=500),
    offset: int = Query(0, ge=0),
):
    """İşlem geçmişi (sayfalı; işlem türü ve 'yalnızca şüpheli' filtresi)."""
    return _logs(
        users_admin.audit_logs(db, action=action, suspicious=suspicious, limit=limit, offset=offset)
    )


# ------------------------------------------------------------------ no-show (S5)


def _no_show_view(db, student_id: uuid.UUID) -> AdminNoShowOut:
    status_, no_shows, restrictions = abuse.admin_overview(db, student_id)
    now = clock.utcnow()
    return AdminNoShowOut(
        count=status_.count,
        threshold=status_.threshold,
        window_days=status_.window_days,
        no_shows=[
            AdminNoShowItem(
                reservation_id=r.id,
                expires_at=r.expires_at,
                listing_name=r.listing.name,
                cafeteria_name=r.listing.cafeteria.name,
                excused=r.no_show_excused,
                excused_at=r.excused_at,
                excuse_note=r.excuse_note,
            )
            for r in no_shows
        ],
        restrictions=[
            AdminRestrictionItem(
                id=x.id,
                reason=x.reason,
                starts_at=x.starts_at,
                ends_at=x.ends_at,
                no_show_count=x.no_show_count,
                lifted_at=x.lifted_at,
                lift_note=x.lift_note,
                active=x.lifted_at is None and x.starts_at <= now < x.ends_at,
            )
            for x in restrictions
        ],
    )


def _student_or_404(db, user_id: uuid.UUID) -> User:
    user = db.get(User, user_id)
    if user is None or user.role != UserRole.STUDENT:
        raise AppError(404, "user_not_found", "Öğrenci bulunamadı.")
    return user


@router.get("/users/{user_id}/no-shows", response_model=AdminNoShowOut)
def user_no_shows(user_id: uuid.UUID, db: DbSession, _: AdminUser):
    """Son 90 günün teslim alınmayan rezervasyonları ve kısıtlama geçmişi."""
    _student_or_404(db, user_id)
    return _no_show_view(db, user_id)


@router.post("/reservations/{reservation_id}/excuse", response_model=AdminNoShowOut)
def excuse_no_show(
    reservation_id: uuid.UUID, body: NoteRequest, request: Request, db: DbSession, admin: AdminUser
):
    """Hatalı no-show kaydını mazeretli sayar (sayaçtan düşer). Aktif kısıtlamayı kaldırmaz."""
    r = abuse.excuse(db, admin, reservation_id, body.note, client_ip(request))
    return _no_show_view(db, r.student_id)


@router.post("/restrictions/{restriction_id}/lift", response_model=AdminNoShowOut)
def lift_restriction(
    restriction_id: uuid.UUID, body: NoteRequest, request: Request, db: DbSession, admin: AdminUser
):
    """Aktif no-show kısıtlamasını gerekçeyle kaldırır (kayıt silinmez)."""
    r = abuse.lift(db, admin, restriction_id, body.note, client_ip(request))
    return _no_show_view(db, r.user_id)
