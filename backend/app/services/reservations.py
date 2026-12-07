"""Öğrenci rezervasyonları (dok. §7.3, §8.3, §8.4, §10.1).

Eşzamanlılık güvenceleri:
1. Porsiyon tek bir koşullu UPDATE ile düşülür (remaining_portions > 0). PostgreSQL satır kilidi
   sayesinde son porsiyonu yalnızca bir istek alabilir; CHECK(remaining >= 0) ikinci güvencedir.
2. Aynı öğrencinin eşzamanlı istekleri, öğrencinin users satırı FOR UPDATE ile kilitlenerek sıraya
   sokulur; böylece "aktif rezervasyon" ve "günlük limit" sayımları yarışa açık değildir.
3. Süre aşımı işi satırları FOR UPDATE SKIP LOCKED ile alır; aynı rezervasyon iki kez işlenmez.

Değişmez kural: ilan.remaining + (RESERVED + PICKED_UP) = ilan.total
"""

import uuid
from collections import Counter
from collections.abc import Iterable
from datetime import datetime, timedelta

from sqlalchemy import and_, case, func, or_, select, update
from sqlalchemy.orm import Session

from app.core import time as clock
from app.core.errors import AppError
from app.models import (
    CancelReason,
    ListingStatus,
    MealListing,
    Reservation,
    ReservationStatus,
    User,
)
from app.services import abuse, audit
from app.services import qr as qr_service
from app.services import settings as settings_service

# Günlük limite SAYILAN iptal nedenleri (onaylı kural: yalnızca öğrencinin kendi iptali)
COUNTED_CANCEL_REASONS = (CancelReason.STUDENT,)


def compute_expiry(
    now: datetime, pickup_start: datetime, pickup_end: datetime, ttl: int
) -> datetime:
    """Süre, teslim başlamadan işlemeye başlamaz; teslim bitişini de aşamaz.

    Örn. teslim 19:00'da başlıyor, öğrenci 18:35'te rezerve etti → 19:15'e kadar geçerli.
    """
    return min(max(now, pickup_start) + timedelta(minutes=ttl), pickup_end)


def _return_portion(db: Session, listing_id: uuid.UUID, now: datetime, count: int = 1) -> None:
    """Porsiyonu ilana iade eder. Tükenmiş ilan, teslim süresi bitmediyse tekrar açılır."""
    db.execute(
        update(MealListing)
        .where(MealListing.id == listing_id)
        .values(
            remaining_portions=MealListing.remaining_portions + count,
            status=case(
                (
                    and_(
                        MealListing.status == ListingStatus.SOLD_OUT,
                        MealListing.pickup_end > now,
                    ),
                    ListingStatus.ACTIVE.value,
                ),
                else_=MealListing.status,
            ),
        )
        .execution_options(synchronize_session=False)
    )


def create(db: Session, student: User, listing_id: uuid.UUID, ip: str | None) -> Reservation:
    now = clock.utcnow()
    rules = settings_service.get_all(db)

    # (2) Aynı öğrencinin eşzamanlı isteklerini sıraya sok
    db.execute(select(User.id).where(User.id == student.id).with_for_update())

    # Süresi geçmiş ama zamanlayıcının henüz işlemediği kendi rezervasyonlarını şimdi kapat
    expire_due(db, now, student_id=student.id)

    # No-show kısıtlaması (yalnızca indirimli rezervasyon; askıda öğünü etkilemez)
    try:
        abuse.ensure_can_reserve(db, student, now)
    except AppError:
        db.commit()  # satır içi süre aşımı yeni bir kısıtlama oluşturmuş olabilir: kaydet
        raise

    active = db.scalar(
        select(func.count()).where(
            Reservation.student_id == student.id, Reservation.status == ReservationStatus.RESERVED
        )
    )
    if active >= rules["max_active_reservations"]:
        db.rollback()
        raise AppError(409, "active_reservation_exists", "Aktif bir rezervasyonunuz bulunuyor.")

    day_start, day_end = clock.istanbul_day_bounds(now)
    today_count = db.scalar(
        select(func.count()).where(
            Reservation.student_id == student.id,
            Reservation.reserved_at >= day_start,
            Reservation.reserved_at < day_end,
            or_(
                Reservation.cancel_reason.is_(None),
                Reservation.cancel_reason.in_(COUNTED_CANCEL_REASONS),
            ),
        )
    )
    if today_count >= rules["daily_reservation_limit"]:
        db.rollback()
        raise AppError(
            429,
            "daily_limit_reached",
            "Bugünkü rezervasyon hakkınızı kullandınız. Limit Türkiye saatiyle 00:00'da yenilenir.",
        )

    listing = db.get(MealListing, listing_id)
    if listing is None:
        db.rollback()
        raise AppError(404, "listing_not_found", "İlan bulunamadı.")
    if not listing.cafeteria.is_active:
        db.rollback()
        raise AppError(409, "listing_unavailable", "Bu ilan artık rezervasyona açık değil.")

    # (1) Atomik porsiyon düşme
    row = db.execute(
        update(MealListing)
        .where(
            MealListing.id == listing_id,
            MealListing.status == ListingStatus.ACTIVE,
            MealListing.remaining_portions > 0,
            MealListing.pickup_end > now,
        )
        .values(
            remaining_portions=MealListing.remaining_portions - 1,
            status=case(
                (MealListing.remaining_portions == 1, ListingStatus.SOLD_OUT.value),
                else_=MealListing.status,
            ),
        )
        .returning(
            MealListing.pickup_start,
            MealListing.pickup_end,
            MealListing.normal_price,
            MealListing.discounted_price,
        )
        .execution_options(synchronize_session=False)
    ).first()
    if row is None:
        db.rollback()
        raise AppError(409, "sold_out", "Bu yemek için porsiyon kalmadı veya ilan kapandı.")

    reservation = Reservation(
        listing_id=listing_id,
        student_id=student.id,
        status=ReservationStatus.RESERVED,
        normal_price_snapshot=row.normal_price,
        price_snapshot=row.discounted_price,
        reserved_at=now,
        expires_at=compute_expiry(
            now, row.pickup_start, row.pickup_end, rules["reservation_ttl_minutes"]
        ),
    )
    db.add(reservation)
    db.flush()
    # QR aynı transaction içinde üretilir: biri başarısız olursa ikisi de geri alınır
    qr_service.create_for_reservation(db, reservation, listing.cafeteria_id)
    audit.record(
        db,
        "RESERVATION_CREATED",
        actor_id=student.id,
        entity_type="reservation",
        entity_id=reservation.id,
        details={"listing_id": str(listing_id)},
        ip_address=ip,
    )
    db.commit()
    db.refresh(reservation)
    return reservation


def cancel_by_student(
    db: Session, student: User, reservation_id: uuid.UUID, ip: str | None
) -> Reservation:
    now = clock.utcnow()
    reservation = db.scalar(
        select(Reservation).where(Reservation.id == reservation_id).with_for_update(of=Reservation)
    )
    if reservation is None or reservation.student_id != student.id:
        db.rollback()
        raise AppError(404, "reservation_not_found", "Rezervasyon bulunamadı.")
    if reservation.status != ReservationStatus.RESERVED:
        db.rollback()
        raise AppError(409, "not_cancellable", "Bu rezervasyon iptal edilemez.")
    if reservation.expires_at <= now:
        _expire(db, [reservation.id], {reservation.listing_id: 1}, now, [reservation.student_id])
        db.commit()
        raise AppError(409, "reservation_expired", "Rezervasyonun süresi dolmuş.")

    reservation.status = ReservationStatus.CANCELLED
    reservation.cancel_reason = CancelReason.STUDENT
    reservation.cancelled_at = now
    _return_portion(db, reservation.listing_id, now)
    qr_service.revoke_for_reservations(db, [reservation.id], now)
    audit.record(
        db,
        "RESERVATION_CANCELLED",
        actor_id=student.id,
        entity_type="reservation",
        entity_id=reservation.id,
        details={"reason": CancelReason.STUDENT.value},
        ip_address=ip,
    )
    db.commit()
    db.refresh(reservation)
    return reservation


def _expire(
    db: Session,
    ids: list[uuid.UUID],
    per_listing: dict[uuid.UUID, int],
    now: datetime,
    student_ids: Iterable[uuid.UUID],
) -> None:
    db.execute(
        update(Reservation)
        .where(Reservation.id.in_(ids), Reservation.status == ReservationStatus.RESERVED)
        .values(status=ReservationStatus.EXPIRED)
        .execution_options(synchronize_session=False)
    )
    for listing_id, n in per_listing.items():
        _return_portion(db, listing_id, now, n)
    qr_service.revoke_for_reservations(db, ids, now)
    for rid in ids:
        audit.record(db, "RESERVATION_EXPIRED", entity_type="reservation", entity_id=rid)
    # Teslim alınmayan rezervasyon = no-show → eşik aşıldıysa kısıtlama (dok. §10.2)
    abuse.evaluate(db, student_ids, now)


def expire_due(
    db: Session, now: datetime, student_id: uuid.UUID | None = None, batch: int = 500
) -> int:
    """Süresi dolmuş RESERVED kayıtları EXPIRED yapar ve porsiyonları iade eder (commit etmez).

    FOR UPDATE SKIP LOCKED: başka bir işlemin (iptal, teslim, başka bir zamanlayıcı) kilitlediği
    satır atlanır; aynı rezervasyon asla iki kez iade edilmez.
    """
    stmt = (
        select(Reservation.id, Reservation.listing_id, Reservation.student_id)
        .where(Reservation.status == ReservationStatus.RESERVED, Reservation.expires_at <= now)
        .order_by(Reservation.expires_at)
        .limit(batch)
        .with_for_update(skip_locked=True)
    )
    if student_id is not None:
        stmt = stmt.where(Reservation.student_id == student_id)
    rows = db.execute(stmt).all()
    if not rows:
        return 0
    _expire(
        db,
        [r.id for r in rows],
        Counter(r.listing_id for r in rows),
        now,
        {r.student_id for r in rows},
    )
    return len(rows)


def close_finished_listings(db: Session, now: datetime) -> int:
    """Teslim süresi biten ilanları kapatır (commit etmez)."""
    result = db.execute(
        update(MealListing)
        .where(
            MealListing.status.in_([ListingStatus.ACTIVE, ListingStatus.SOLD_OUT]),
            MealListing.pickup_end <= now,
        )
        .values(status=ListingStatus.CLOSED, closed_at=now)
        .execution_options(synchronize_session=False)
    )
    return result.rowcount or 0


def active_for(db: Session, student: User) -> Reservation | None:
    return db.scalar(
        select(Reservation)
        .where(
            Reservation.student_id == student.id,
            Reservation.status == ReservationStatus.RESERVED,
            Reservation.expires_at > clock.utcnow(),
        )
        .order_by(Reservation.reserved_at.desc())
    )


def history_for(db: Session, student: User, limit: int = 20) -> list[Reservation]:
    return list(
        db.scalars(
            select(Reservation)
            .where(Reservation.student_id == student.id)
            .order_by(Reservation.reserved_at.desc())
            .limit(limit)
        ).all()
    )


def today_usage(db: Session, student: User) -> tuple[int, int]:
    """(bugün kullanılan, günlük limit) – arayüzde "kalan hak" göstermek için."""
    now = clock.utcnow()
    day_start, day_end = clock.istanbul_day_bounds(now)
    used = db.scalar(
        select(func.count()).where(
            Reservation.student_id == student.id,
            Reservation.reserved_at >= day_start,
            Reservation.reserved_at < day_end,
            or_(
                Reservation.cancel_reason.is_(None),
                Reservation.cancel_reason.in_(COUNTED_CANCEL_REASONS),
            ),
        )
    )
    return used, int(settings_service.get(db, "daily_reservation_limit"))
