"""Yemekhane görevlisi uç noktaları. Görevli yalnızca atandığı yemekhanelerde işlem yapar."""

import uuid

from fastapi import APIRouter, Request, status

from app.deps import DbSession, StaffUser, client_ip, rate_limit
from app.schemas.meals import (
    AddPortions,
    DeliveryHistoryItem,
    DeliveryOut,
    DeliveryVerify,
    ListingCreate,
    ReservationCounts,
    StaffContextOut,
    StaffListingOut,
)
from app.services import cafeterias as cafeteria_service
from app.services import listings as listing_service
from app.services import qr as qr_service
from app.services import settings as settings_service

router = APIRouter(prefix="/staff", tags=["staff"])


def _out(item: listing_service.ListingWithCounts) -> StaffListingOut:
    fields = {c: getattr(item.listing, c) for c in StaffListingOut.model_fields if c != "counts"}
    fields["cafeteria"] = item.listing.cafeteria
    fields["counts"] = ReservationCounts(
        reserved=item.reserved,
        picked_up=item.picked_up,
        expired=item.expired,
        cancelled=item.cancelled,
    )
    return StaffListingOut.model_validate(fields, from_attributes=True)


@router.get("/context", response_model=StaffContextOut)
def staff_context(db: DbSession, staff: StaffUser):
    """Görevlinin aktif yemekhaneleri ve ilan formunda gösterilecek fiyat/ağırlık ayarları."""
    return StaffContextOut(
        cafeterias=cafeteria_service.staff_active_cafeterias(db, staff.id),
        discount_rate=int(settings_service.get(db, "discount_rate")),
        default_portion_weight_kg=float(settings_service.get(db, "default_portion_weight_kg")),
    )


@router.get("/listings", response_model=list[StaffListingOut])
def today_listings(db: DbSession, staff: StaffUser):
    """Görevlinin atandığı yemekhanelerin bugünkü ilanları ve rezervasyon/teslim sayıları."""
    return [_out(x) for x in listing_service.staff_today(db, staff)]


@router.post("/listings", status_code=status.HTTP_201_CREATED, response_model=StaffListingOut)
def create_listing(body: ListingCreate, request: Request, db: DbSession, staff: StaffUser):
    """Kalan porsiyon ilanı oluşturur (indirimli fiyat sunucuda hesaplanır; saatler TR saatidir)."""
    listing = listing_service.create(
        db, staff, listing_service.NewListing(**body.model_dump()), client_ip(request)
    )
    return _out(listing_service.ListingWithCounts(listing, 0, 0, 0, 0))


@router.post(
    "/deliveries/verify", response_model=DeliveryOut, dependencies=[rate_limit("delivery_verify")]
)
def verify_delivery(body: DeliveryVerify, request: Request, db: DbSession, staff: StaffUser):
    """QR'ı (veya kısa kodu) doğrular; tüm kontroller geçerse teslimatı atomik olarak tamamlar.

    Hata kodları: qr_invalid (404), wrong_cafeteria (409), qr_already_used (409),
    reservation_cancelled / qr_expired (410), not_assigned (403), too_many_failed_scans (429).
    """
    delivery = qr_service.verify_and_deliver(
        db, staff, body.cafeteria_id, body.code, client_ip(request)
    )
    # Yanıt, indirimli rezervasyon ve askıda öğün için BİREBİR aynıdır (dok. §9.4)
    return DeliveryOut(
        delivery_id=delivery.delivery_id,
        delivered_at=delivery.delivered_at,
        message="Teslim edilebilir: 1 porsiyon",
    )


@router.get("/deliveries", response_model=list[DeliveryHistoryItem])
def delivery_history(cafeteria_id: uuid.UUID, db: DbSession, staff: StaffUser):
    """Bugünün (TR) teslimatları. Öğrenci kimliği ve teslimat türü gösterilmez."""
    return [
        DeliveryHistoryItem(
            delivery_id=r.delivery_id, delivered_at=r.delivered_at, delivered_by=r.delivered_by
        )
        for r in qr_service.deliveries_today(db, staff, cafeteria_id)
    ]


@router.post("/listings/{listing_id}/add-portions", response_model=StaffListingOut)
def add_portions(
    listing_id: uuid.UUID, body: AddPortions, request: Request, db: DbSession, staff: StaffUser
):
    """İlana porsiyon ekler (porsiyon yalnızca artırılabilir)."""
    listing = listing_service.add_portions(db, staff, listing_id, body.count, client_ip(request))
    return _out(listing_service.with_counts(db, listing))


@router.post("/listings/{listing_id}/close", response_model=StaffListingOut)
def close_listing(listing_id: uuid.UUID, request: Request, db: DbSession, staff: StaffUser):
    """İlanı erken kapatır; aktif rezervasyonlar iptal edilir (öğrencinin hakkından sayılmaz)."""
    listing = listing_service.close(db, staff, listing_id, client_ip(request))
    return _out(listing_service.with_counts(db, listing))
