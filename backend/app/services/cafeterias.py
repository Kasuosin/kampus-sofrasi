"""Yemekhane yönetimi ve görevli ataması (yalnızca yönetici)."""

import uuid

from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.errors import AppError
from app.models import Cafeteria, StaffAssignment, User, UserRole
from app.services import audit


def _get(db: Session, cafeteria_id: uuid.UUID) -> Cafeteria:
    cafeteria = db.get(Cafeteria, cafeteria_id)
    if cafeteria is None:
        raise AppError(404, "cafeteria_not_found", "Yemekhane bulunamadı.")
    return cafeteria


def _ensure_unique_name(db: Session, name: str, exclude_id: uuid.UUID | None = None) -> None:
    stmt = select(Cafeteria.id).where(func.lower(Cafeteria.name) == name.lower())
    if exclude_id:
        stmt = stmt.where(Cafeteria.id != exclude_id)
    if db.scalar(stmt) is not None:
        raise AppError(409, "cafeteria_exists", "Bu adla bir yemekhane zaten var.")


def list_all(db: Session) -> list[Cafeteria]:
    return list(db.scalars(select(Cafeteria).order_by(Cafeteria.name)).all())


def create(
    db: Session, name: str, location: str | None, actor_id: uuid.UUID, ip: str | None
) -> Cafeteria:
    _ensure_unique_name(db, name)
    cafeteria = Cafeteria(name=name, location=location)
    db.add(cafeteria)
    db.flush()
    audit.record(
        db,
        "CAFETERIA_CREATED",
        actor_id=actor_id,
        entity_type="cafeteria",
        entity_id=cafeteria.id,
        details={"name": name},
        ip_address=ip,
    )
    db.commit()
    return cafeteria


def update(
    db: Session, cafeteria_id: uuid.UUID, changes: dict, actor_id: uuid.UUID, ip: str | None
) -> Cafeteria:
    """Ad/konum düzenleme ve pasifleştirme. Yemekhane silinmez (geçmiş kayıtlar korunur)."""
    cafeteria = _get(db, cafeteria_id)
    if "name" in changes:
        _ensure_unique_name(db, changes["name"], exclude_id=cafeteria.id)
    for field, value in changes.items():
        setattr(cafeteria, field, value)
    audit.record(
        db,
        "CAFETERIA_UPDATED",
        actor_id=actor_id,
        entity_type="cafeteria",
        entity_id=cafeteria.id,
        details=changes,
        ip_address=ip,
    )
    db.commit()
    return cafeteria


def list_staff_users(db: Session) -> list[User]:
    return list(
        db.scalars(select(User).where(User.role == UserRole.STAFF).order_by(User.full_name)).all()
    )


def staff_of(db: Session, cafeteria_id: uuid.UUID) -> list[User]:
    _get(db, cafeteria_id)
    return list(
        db.scalars(
            select(User)
            .join(StaffAssignment, StaffAssignment.user_id == User.id)
            .where(StaffAssignment.cafeteria_id == cafeteria_id)
            .order_by(User.full_name)
        ).all()
    )


def assign_staff(
    db: Session, cafeteria_id: uuid.UUID, user_id: uuid.UUID, actor_id: uuid.UUID, ip: str | None
) -> None:
    _get(db, cafeteria_id)
    user = db.get(User, user_id)
    if user is None or user.role != UserRole.STAFF:
        raise AppError(422, "not_staff", "Yalnızca görevli rolündeki kullanıcılar atanabilir.")
    db.add(StaffAssignment(user_id=user_id, cafeteria_id=cafeteria_id))
    try:
        db.flush()
    except IntegrityError:
        db.rollback()
        return  # zaten atanmış: işlem idempotent
    audit.record(
        db,
        "STAFF_ASSIGNED",
        actor_id=actor_id,
        entity_type="cafeteria",
        entity_id=cafeteria_id,
        details={"user_id": str(user_id)},
        ip_address=ip,
    )
    db.commit()


def unassign_staff(
    db: Session, cafeteria_id: uuid.UUID, user_id: uuid.UUID, actor_id: uuid.UUID, ip: str | None
) -> None:
    result = db.execute(
        delete(StaffAssignment).where(
            StaffAssignment.cafeteria_id == cafeteria_id, StaffAssignment.user_id == user_id
        )
    )
    if result.rowcount:
        audit.record(
            db,
            "STAFF_UNASSIGNED",
            actor_id=actor_id,
            entity_type="cafeteria",
            entity_id=cafeteria_id,
            details={"user_id": str(user_id)},
            ip_address=ip,
        )
    db.commit()


def assigned_cafeteria_ids(db: Session, user_id: uuid.UUID) -> set[uuid.UUID]:
    return set(
        db.scalars(
            select(StaffAssignment.cafeteria_id).where(StaffAssignment.user_id == user_id)
        ).all()
    )


def staff_active_cafeterias(db: Session, user_id: uuid.UUID) -> list[Cafeteria]:
    return list(
        db.scalars(
            select(Cafeteria)
            .join(StaffAssignment, StaffAssignment.cafeteria_id == Cafeteria.id)
            .where(StaffAssignment.user_id == user_id, Cafeteria.is_active.is_(True))
            .order_by(Cafeteria.name)
        ).all()
    )
