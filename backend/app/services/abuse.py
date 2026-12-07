"""No-show ve rezervasyon kısıtlaması (dok. §10.2). Yalnızca İNDİRİMLİ rezervasyonları kapsar;
Askıda Öğün bu yaptırımdan etkilenmez (onaylı karar).

Kurallar (sistem ayarlarından):
- no-show = süresi dolarak EXPIRED olan ve mazeretli sayılmamış indirimli rezervasyon.
  Öğrencinin kendi iptali, görevli/yönetici iptali ve askıda öğün kodlarının süresinin dolması
  no-show DEĞİLDİR.
- Son `no_show_window_days` (30) gün içinde `no_show_threshold` (3) no-show → `restriction_days`
  (7) gün indirimli rezervasyon yasağı.
- Aynı no-show iki kez yaptırıma yol açmaz: sayım, öğrencinin son otomatik kısıtlamasının başladığı
  andan SONRAKİ no-show'lara bakar. (Aksi halde yasak bittiği an aynı 3 kayıt yeni yasak doğururdu.)
- Bir rezervasyon yalnızca bir kez EXPIRED olur (durum geçişi koşullu UPDATE ile) → bir kez sayılır.
- Eşzamanlılık: öğrenci başına PostgreSQL advisory lock; zamanlayıcı ve satır içi süre aşımı aynı
  anda değerlendirse bile tek kısıtlama oluşur.
"""

import uuid
from collections.abc import Iterable
from dataclasses import dataclass
from datetime import datetime, timedelta

from sqlalchemy import func, select, text
from sqlalchemy.orm import Session

from app.core import time as clock
from app.core.errors import AppError
from app.models import (
    Reservation,
    ReservationStatus,
    RestrictionReason,
    User,
    UserRestriction,
)
from app.services import audit
from app.services import settings as settings_service


def _lock_student(db: Session, student_id: uuid.UUID) -> None:
    db.execute(
        text("SELECT pg_advisory_xact_lock(hashtextextended(:k, 0))"),
        {"k": f"no-show:{student_id}"},
    )


def active_restriction(db: Session, user_id: uuid.UUID, now: datetime) -> UserRestriction | None:
    return db.scalar(
        select(UserRestriction)
        .where(
            UserRestriction.user_id == user_id,
            UserRestriction.lifted_at.is_(None),
            UserRestriction.starts_at <= now,
            UserRestriction.ends_at > now,
        )
        .order_by(UserRestriction.ends_at.desc())
        .limit(1)
    )


def _count_since(db: Session, student_id: uuid.UUID, now: datetime, rules: dict) -> datetime:
    window_start = now - timedelta(days=rules["no_show_window_days"])
    last_auto = db.scalar(
        select(func.max(UserRestriction.starts_at)).where(
            UserRestriction.user_id == student_id,
            UserRestriction.reason == RestrictionReason.NO_SHOW_LIMIT,
        )
    )
    return max(window_start, last_auto) if last_auto else window_start


def counted_no_shows(
    db: Session, student_id: uuid.UUID, now: datetime, rules: dict
) -> list[Reservation]:
    since = _count_since(db, student_id, now, rules)
    return list(
        db.scalars(
            select(Reservation)
            .where(
                Reservation.student_id == student_id,
                Reservation.status == ReservationStatus.EXPIRED,
                Reservation.no_show_excused.is_(False),
                Reservation.expires_at > since,
                Reservation.expires_at <= now,
            )
            .order_by(Reservation.expires_at)
        ).all()
    )


def evaluate(db: Session, student_ids: Iterable[uuid.UUID], now: datetime) -> int:
    """Süre aşımından sonra çağrılır; eşiği aşan öğrenciye kısıtlama uygular (commit etmez)."""
    rules = settings_service.get_all(db)
    created = 0
    for sid in sorted(set(student_ids), key=str):  # sabit sıra: kilitlenme riskini azaltır
        _lock_student(db, sid)
        if active_restriction(db, sid, now) is not None:
            continue
        count = len(counted_no_shows(db, sid, now, rules))
        if count < rules["no_show_threshold"]:
            continue
        r = UserRestriction(
            user_id=sid,
            reason=RestrictionReason.NO_SHOW_LIMIT,
            starts_at=now,
            ends_at=now + timedelta(days=rules["restriction_days"]),
            no_show_count=count,
        )
        db.add(r)
        db.flush()
        audit.record(
            db,
            "RESTRICTION_APPLIED",
            entity_type="user",
            entity_id=sid,
            details={
                "no_show_count": count,
                "days": rules["restriction_days"],
                "restriction_id": str(r.id),
            },
        )
        created += 1
    return created


def ensure_can_reserve(db: Session, student: User, now: datetime) -> None:
    r = active_restriction(db, student.id, now)
    if r is not None:
        until = r.ends_at.astimezone(clock.TR_TZ).strftime("%d.%m.%Y %H:%M")
        raise AppError(
            403,
            "reservation_restricted",
            f"Teslim alınmayan rezervasyonlar nedeniyle indirimli rezervasyon yapma hakkınız "
            f"{until} tarihine kadar kısıtlandı. Askıda Öğün hakkınız etkilenmez.",
        )


@dataclass
class NoShowStatus:
    window_days: int
    threshold: int
    restriction_days: int
    count: int
    counted_at: list[datetime]  # sayılan no-show anları (eskiden yeniye)
    next_drop_at: datetime | None  # en eski kaydın sayımdan düşeceği an
    restriction: UserRestriction | None


def status_for(db: Session, student_id: uuid.UUID) -> NoShowStatus:
    now = clock.utcnow()
    rules = settings_service.get_all(db)
    restriction = active_restriction(db, student_id, now)
    counted = [] if restriction else counted_no_shows(db, student_id, now, rules)
    return NoShowStatus(
        window_days=rules["no_show_window_days"],
        threshold=rules["no_show_threshold"],
        restriction_days=rules["restriction_days"],
        count=len(counted),
        counted_at=[r.expires_at for r in counted],
        next_drop_at=(counted[0].expires_at + timedelta(days=rules["no_show_window_days"]))
        if counted
        else None,
        restriction=restriction,
    )


# ------------------------------------------------------------------ yönetici


def excuse(
    db: Session, admin: User, reservation_id: uuid.UUID, note: str, ip: str | None
) -> Reservation:
    """Hatalı no-show kaydını mazeretli sayar. Kayıt silinmez; mevcut kısıtlama OTOMATİK kalkmaz
    (yönetici gerekirse ayrıca kaldırır)."""
    r = db.scalar(
        select(Reservation).where(Reservation.id == reservation_id).with_for_update(of=Reservation)
    )
    if r is None:
        db.rollback()
        raise AppError(404, "reservation_not_found", "Rezervasyon bulunamadı.")
    if r.status != ReservationStatus.EXPIRED:
        db.rollback()
        raise AppError(
            409,
            "not_a_no_show",
            "Yalnızca teslim alınmamış (süresi dolmuş) rezervasyonlar düzeltilebilir.",
        )
    if r.no_show_excused:
        db.rollback()
        raise AppError(409, "already_excused", "Bu kayıt zaten mazeretli sayılmış.")
    r.no_show_excused = True
    r.excused_by = admin.id
    r.excused_at = clock.utcnow()
    r.excuse_note = note
    audit.record(
        db,
        "NO_SHOW_EXCUSED",
        actor_id=admin.id,
        entity_type="user",
        entity_id=r.student_id,
        details={"reservation_id": str(r.id), "note": note},
        ip_address=ip,
    )
    db.commit()
    return r


def lift(
    db: Session, admin: User, restriction_id: uuid.UUID, note: str, ip: str | None
) -> UserRestriction:
    r = db.scalar(
        select(UserRestriction).where(UserRestriction.id == restriction_id).with_for_update()
    )
    if r is None:
        db.rollback()
        raise AppError(404, "restriction_not_found", "Kısıtlama bulunamadı.")
    if r.lifted_at is not None:
        db.rollback()
        raise AppError(409, "already_lifted", "Kısıtlama zaten kaldırılmış.")
    r.lifted_at = clock.utcnow()
    r.lifted_by = admin.id
    r.lift_note = note
    audit.record(
        db,
        "RESTRICTION_LIFTED",
        actor_id=admin.id,
        entity_type="user",
        entity_id=r.user_id,
        details={"restriction_id": str(r.id), "note": note},
        ip_address=ip,
    )
    db.commit()
    return r


def admin_overview(db: Session, student_id: uuid.UUID, days: int = 90):
    since = clock.utcnow() - timedelta(days=days)
    no_shows = list(
        db.scalars(
            select(Reservation)
            .where(
                Reservation.student_id == student_id,
                Reservation.status == ReservationStatus.EXPIRED,
                Reservation.expires_at >= since,
            )
            .order_by(Reservation.expires_at.desc())
        ).all()
    )
    restrictions = list(
        db.scalars(
            select(UserRestriction)
            .where(UserRestriction.user_id == student_id)
            .order_by(UserRestriction.starts_at.desc())
        ).all()
    )
    return status_for(db, student_id), no_shows, restrictions
