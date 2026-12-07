"""Görevlinin kalan porsiyon ilanları (dok. §7)."""

import uuid
from dataclasses import dataclass
from datetime import time, timedelta
from decimal import ROUND_HALF_UP, Decimal

from sqlalchemy import func, or_, select
from sqlalchemy.orm import Session

from app.core import time as clock
from app.core.errors import AppError
from app.models import Cafeteria, ListingStatus, MealListing, Reservation, ReservationStatus, User
from app.services import audit
from app.services import cafeterias as cafeteria_service
from app.services import settings as settings_service

MAX_PICKUP_WINDOW = timedelta(hours=6)
CENT = Decimal("0.01")
GRAM = Decimal("0.001")


def discounted_price(normal_price: Decimal, discount_rate: Decimal) -> Decimal:
    """İndirimli fiyat = normal × (1 − oran/100), kuruşa yuvarlanır (yarım yukarı)."""
    return (normal_price * (Decimal(100) - discount_rate) / Decimal(100)).quantize(
        CENT, rounding=ROUND_HALF_UP
    )


@dataclass
class NewListing:
    cafeteria_id: uuid.UUID
    name: str
    description: str | None
    allergens: str | None
    normal_price: Decimal
    total_portions: int
    pickup_start: time  # Türkiye saati, bugün
    pickup_end: time
    portion_weight_kg: Decimal | None  # verilirse "ölçülmüş"; yoksa sistem ayarı (tahmini)


def create(db: Session, staff: User, data: NewListing, ip: str | None) -> MealListing:
    now = clock.utcnow()
    cafeteria = db.get(Cafeteria, data.cafeteria_id)
    if cafeteria is None or data.cafeteria_id not in cafeteria_service.assigned_cafeteria_ids(
        db, staff.id
    ):
        raise AppError(403, "not_assigned", "Bu yemekhane için ilan oluşturma yetkiniz yok.")
    if not cafeteria.is_active:
        raise AppError(409, "cafeteria_inactive", "Bu yemekhane pasif durumda.")

    today = clock.istanbul_today(now)
    pickup_start = clock.istanbul_local_to_utc(today, data.pickup_start)
    pickup_end = clock.istanbul_local_to_utc(today, data.pickup_end)
    if pickup_end <= pickup_start:
        raise AppError(
            422, "invalid_pickup_window", "Teslim bitiş saati başlangıçtan sonra olmalı."
        )
    if pickup_end <= now:
        raise AppError(422, "pickup_in_past", "Teslim bitiş saati geçmiş olamaz.")
    if pickup_end - pickup_start > MAX_PICKUP_WINDOW:
        raise AppError(422, "pickup_window_too_long", "Teslim aralığı en fazla 6 saat olabilir.")

    rate = settings_service.get_decimal(db, "discount_rate").quantize(CENT)
    measured = data.portion_weight_kg is not None
    weight = (
        data.portion_weight_kg
        if measured
        else settings_service.get_decimal(db, "default_portion_weight_kg")
    ).quantize(GRAM)

    listing = MealListing(
        cafeteria_id=cafeteria.id,
        created_by=staff.id,
        name=data.name,
        description=data.description,
        allergens=data.allergens,
        normal_price=data.normal_price,
        discount_rate=rate,
        discounted_price=discounted_price(data.normal_price, rate),
        total_portions=data.total_portions,
        remaining_portions=data.total_portions,
        portion_weight_kg=weight,
        portion_weight_measured=measured,
        pickup_start=pickup_start,
        pickup_end=pickup_end,
        status=ListingStatus.ACTIVE,
        # "bugünün ilanları" sorgusu uygulama saatiyle yapıldığı için aynı kaynaktan atanır
        created_at=now,
    )
    db.add(listing)
    db.flush()
    audit.record(
        db,
        "LISTING_CREATED",
        actor_id=staff.id,
        entity_type="meal_listing",
        entity_id=listing.id,
        details={"cafeteria_id": str(cafeteria.id), "portions": data.total_portions},
        ip_address=ip,
    )
    db.commit()
    return listing


def visible_to_students(db: Session) -> list[MealListing]:
    now = clock.utcnow()
    return list(
        db.scalars(
            select(MealListing)
            .join(Cafeteria, Cafeteria.id == MealListing.cafeteria_id)
            .where(
                MealListing.status == ListingStatus.ACTIVE,
                MealListing.remaining_portions > 0,
                MealListing.pickup_end > now,
                Cafeteria.is_active.is_(True),
            )
            .order_by(MealListing.pickup_end)
        ).all()
    )


def _get_for_staff(db: Session, staff: User, listing_id: uuid.UUID) -> MealListing:
    listing = db.scalar(
        select(MealListing).where(MealListing.id == listing_id).with_for_update(of=MealListing)
    )
    # Atanmadığı yemekhanenin ilanı görevliye "yok" gibi görünür
    if listing is None or listing.cafeteria_id not in cafeteria_service.assigned_cafeteria_ids(
        db, staff.id
    ):
        db.rollback()
        raise AppError(404, "listing_not_found", "İlan bulunamadı.")
    return listing


def add_portions(
    db: Session, staff: User, listing_id: uuid.UUID, count: int, ip: str | None
) -> MealListing:
    """GEÇİCİ KARAR (dok. §7.5): görevli aktif ilanda porsiyonu yalnızca ARTIRABİLİR."""
    now = clock.utcnow()
    listing = _get_for_staff(db, staff, listing_id)
    if listing.status == ListingStatus.CLOSED or listing.pickup_end <= now:
        db.rollback()
        raise AppError(409, "listing_closed", "Kapanmış ilana porsiyon eklenemez.")
    if listing.total_portions + count > 2000:
        db.rollback()
        raise AppError(422, "too_many_portions", "Bir ilanda en fazla 2000 porsiyon olabilir.")
    listing.total_portions += count
    listing.remaining_portions += count
    if listing.status == ListingStatus.SOLD_OUT:
        listing.status = ListingStatus.ACTIVE
    audit.record(
        db,
        "LISTING_PORTIONS_ADDED",
        actor_id=staff.id,
        entity_type="meal_listing",
        entity_id=listing.id,
        details={"added": count},
        ip_address=ip,
    )
    db.commit()
    return listing


def close(db: Session, staff: User, listing_id: uuid.UUID, ip: str | None) -> MealListing:
    """İlanı erken kapatır: yeni rezervasyon alınmaz; mevcut RESERVED kayıtlar süreleri boyunca
    geçerlidir (dok. §7.5)."""
    listing = _get_for_staff(db, staff, listing_id)
    if listing.status != ListingStatus.CLOSED:
        listing.status = ListingStatus.CLOSED
        listing.closed_at = clock.utcnow()
        audit.record(
            db,
            "LISTING_CLOSED",
            actor_id=staff.id,
            entity_type="meal_listing",
            entity_id=listing.id,
            ip_address=ip,
        )
    db.commit()
    return listing


@dataclass
class ListingWithCounts:
    listing: MealListing
    reserved: int
    picked_up: int
    expired: int
    cancelled: int


def with_counts(db: Session, listing: MealListing) -> ListingWithCounts:
    counts = dict(
        db.execute(
            select(Reservation.status, func.count())
            .where(Reservation.listing_id == listing.id)
            .group_by(Reservation.status)
        ).all()
    )
    return ListingWithCounts(
        listing=listing,
        reserved=counts.get(ReservationStatus.RESERVED, 0),
        picked_up=counts.get(ReservationStatus.PICKED_UP, 0),
        expired=counts.get(ReservationStatus.EXPIRED, 0),
        cancelled=counts.get(ReservationStatus.CANCELLED, 0),
    )


def staff_today(db: Session, staff: User) -> list[ListingWithCounts]:
    """Görevlinin yemekhanelerinde bugün (TR) oluşturulan veya hâlâ açık olan ilanlar."""
    now = clock.utcnow()
    day_start, _ = clock.istanbul_day_bounds(now)
    ids = cafeteria_service.assigned_cafeteria_ids(db, staff.id)
    if not ids:
        return []
    listings = db.scalars(
        select(MealListing)
        .where(
            MealListing.cafeteria_id.in_(ids),
            or_(MealListing.created_at >= day_start, MealListing.status != ListingStatus.CLOSED),
        )
        .order_by(MealListing.created_at.desc())
    ).all()
    counts: dict[tuple[uuid.UUID, ReservationStatus], int] = {
        (lid, st): n
        for lid, st, n in db.execute(
            select(Reservation.listing_id, Reservation.status, func.count())
            .where(Reservation.listing_id.in_([x.id for x in listings]))
            .group_by(Reservation.listing_id, Reservation.status)
        ).all()
    }
    return [
        ListingWithCounts(
            listing=x,
            reserved=counts.get((x.id, ReservationStatus.RESERVED), 0),
            picked_up=counts.get((x.id, ReservationStatus.PICKED_UP), 0),
            expired=counts.get((x.id, ReservationStatus.EXPIRED), 0),
            cancelled=counts.get((x.id, ReservationStatus.CANCELLED), 0),
        )
        for x in listings
    ]
