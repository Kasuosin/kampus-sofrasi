"""Öğrenci uç noktaları: aktif ilanlar ve rezervasyonlar."""

import uuid

from fastapi import APIRouter, Request, status

from app.core import time as clock
from app.core.errors import AppError
from app.deps import DbSession, StudentUser, client_ip
from app.models import ListingStatus
from app.schemas.meals import ListingOut, MyReservationsOut, ReservationCreate, ReservationOut
from app.services import listings as listing_service
from app.services import reservations as reservation_service

router = APIRouter(tags=["student"])


@router.get("/listings", response_model=list[ListingOut])
def active_listings(db: DbSession, _: StudentUser):
    """Şu an rezerve edilebilir ilanlar (aktif yemekhane, porsiyon > 0, teslim süresi bitmemiş)."""
    return listing_service.visible_to_students(db)


@router.get("/listings/{listing_id}", response_model=ListingOut)
def listing_detail(listing_id: uuid.UUID, db: DbSession, _: StudentUser):
    match = [x for x in listing_service.visible_to_students(db) if x.id == listing_id]
    if not match or match[0].status != ListingStatus.ACTIVE:
        raise AppError(
            404, "listing_not_found", "İlan bulunamadı veya artık rezervasyona açık değil."
        )
    return match[0]


@router.post("/reservations", status_code=status.HTTP_201_CREATED, response_model=ReservationOut)
def create_reservation(
    body: ReservationCreate, request: Request, db: DbSession, student: StudentUser
):
    return reservation_service.create(db, student, body.listing_id, client_ip(request))


@router.get("/reservations/me", response_model=MyReservationsOut)
def my_reservations(db: DbSession, student: StudentUser):
    used, limit = reservation_service.today_usage(db, student)
    return MyReservationsOut(
        server_time=clock.utcnow(),
        active=reservation_service.active_for(db, student),
        history=reservation_service.history_for(db, student),
        today_used=used,
        daily_limit=limit,
    )


@router.post("/reservations/{reservation_id}/cancel", response_model=ReservationOut)
def cancel_reservation(
    reservation_id: uuid.UUID, request: Request, db: DbSession, student: StudentUser
):
    return reservation_service.cancel_by_student(db, student, reservation_id, client_ip(request))
