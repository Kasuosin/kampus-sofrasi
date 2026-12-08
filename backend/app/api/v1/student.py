"""Öğrenci uç noktaları: aktif ilanlar ve rezervasyonlar."""

import uuid

from fastapi import APIRouter, Request, status

from app.core import time as clock
from app.core.errors import AppError
from app.deps import DbSession, StudentUser, client_ip, rate_limit
from app.models import ListingStatus
from app.schemas.meals import (
    ListingOut,
    MyReservationsOut,
    NoShowStatusOut,
    QrOut,
    ReservationCreate,
    ReservationOut,
    RestrictionOut,
)
from app.services import abuse
from app.services import listings as listing_service
from app.services import qr as qr_service
from app.services import reservations as reservation_service

router = APIRouter(tags=["student"])


@router.get("/listings", response_model=list[ListingOut])
def active_listings(db: DbSession, _: StudentUser):
    """Şu an rezerve edilebilir ilanlar (aktif yemekhane, porsiyon > 0, teslim süresi bitmemiş)."""
    return listing_service.visible_to_students(db)


@router.get("/listings/{listing_id}", response_model=ListingOut)
def listing_detail(listing_id: uuid.UUID, db: DbSession, _: StudentUser):
    """Tek ilanın ayrıntısı (yalnızca şu an öğrencilere görünen ilanlar)."""
    match = [x for x in listing_service.visible_to_students(db) if x.id == listing_id]
    if not match or match[0].status != ListingStatus.ACTIVE:
        raise AppError(
            404, "listing_not_found", "İlan bulunamadı veya artık rezervasyona açık değil."
        )
    return match[0]


@router.post(
    "/reservations",
    status_code=status.HTTP_201_CREATED,
    response_model=ReservationOut,
    dependencies=[rate_limit("reservation_create")],
)
def create_reservation(
    body: ReservationCreate, request: Request, db: DbSession, student: StudentUser
):
    """İndirimli rezervasyon oluşturur (porsiyon atomik düşülür; limitler ve no-show kısıtlaması
    uygulanır).
    """
    return reservation_service.create(db, student, body.listing_id, client_ip(request))


@router.get("/reservations/me", response_model=MyReservationsOut)
def my_reservations(db: DbSession, student: StudentUser):
    # Zamanlayıcı henüz çalışmadıysa öğrencinin süresi dolmuş rezervasyonlarını şimdi kapat:
    # böylece "aktif" kaybolduğunda geçmişte durumu EXPIRED olarak görünür (arayüz nedenini bilir)
    """Aktif rezervasyon, geçmiş, günlük kullanım, sunucu saati ve no-show durumu."""
    if reservation_service.expire_due(db, clock.utcnow(), student_id=student.id):
        db.commit()
    used, limit = reservation_service.today_usage(db, student)
    return MyReservationsOut(
        server_time=clock.utcnow(),
        active=reservation_service.active_for(db, student),
        history=reservation_service.history_for(db, student),
        today_used=used,
        daily_limit=limit,
        no_show=_no_show_out(db, student),
    )


@router.get("/reservations/{reservation_id}/qr", response_model=QrOut)
def reservation_qr(reservation_id: uuid.UUID, db: DbSession, student: StudentUser):
    """Aktif rezervasyonun teslimat QR'ı. İptal edilmiş/süresi dolmuş/teslim alınmış ise 410."""
    reservation, view = qr_service.for_student(db, student, reservation_id)
    return QrOut(
        reservation=ReservationOut.model_validate(reservation),
        qr_payload=view.payload,
        manual_code=view.manual_code,
        server_time=clock.utcnow(),
    )


@router.post("/reservations/{reservation_id}/cancel", response_model=ReservationOut)
def cancel_reservation(
    reservation_id: uuid.UUID, request: Request, db: DbSession, student: StudentUser
):
    """Öğrencinin kendi aktif rezervasyonunu iptal eder; porsiyon iade edilir, QR geçersizleşir."""
    return reservation_service.cancel_by_student(db, student, reservation_id, client_ip(request))


def _no_show_out(db, student) -> NoShowStatusOut:
    s = abuse.status_for(db, student.id)
    return NoShowStatusOut(
        window_days=s.window_days,
        threshold=s.threshold,
        restriction_days=s.restriction_days,
        count=s.count,
        counted_at=s.counted_at,
        next_drop_at=s.next_drop_at,
        restriction=RestrictionOut.model_validate(s.restriction) if s.restriction else None,
    )


@router.get("/me/no-show", response_model=NoShowStatusOut)
def my_no_show(db: DbSession, student: StudentUser):
    """No-show sayacı ve (varsa) aktif indirimli rezervasyon kısıtlaması."""
    if reservation_service.expire_due(db, clock.utcnow(), student_id=student.id):
        db.commit()
    return _no_show_out(db, student)
