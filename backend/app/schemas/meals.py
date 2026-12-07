import uuid
from datetime import datetime, time
from decimal import Decimal
from typing import Annotated

from pydantic import (
    BaseModel,
    ConfigDict,
    Field,
    StrictFloat,
    StrictInt,
    StrictStr,
    StringConstraints,
)

from app.models import CancelReason, ListingStatus, ReservationStatus

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=120)]
OptText500 = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)] | None
OptText300 = Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None
OptText200 = Annotated[str, StringConstraints(strip_whitespace=True, max_length=200)] | None


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ------------------------------------------------------------------ yemekhane


class CafeteriaCreate(BaseModel):
    name: Name
    location: OptText200 = None


class CafeteriaUpdate(BaseModel):
    name: Name | None = None
    location: OptText200 = None
    is_active: bool | None = None


class WindowOut(ORM):
    label: str | None
    start_time: time
    end_time: time


class CafeteriaOut(ORM):
    id: uuid.UUID
    name: str
    location: str | None
    is_active: bool
    service_windows: list[WindowOut] = []


class StaffUserOut(BaseModel):
    id: uuid.UUID
    full_name: str | None
    email: str | None


# ------------------------------------------------------------------ ayarlar


class SettingOut(BaseModel):
    key: str
    label: str
    kind: str  # int | float | date
    value: int | float | str
    minimum: int | float | None
    maximum: int | float | None


class SettingsUpdate(BaseModel):
    # Strict: JSON true/false sessizce 1/0'a dönüştürülmez
    values: dict[str, StrictInt | StrictFloat | StrictStr] = Field(
        examples=[{"daily_reservation_limit": 2, "academic_term_end": "2027-01-31"}]
    )


# ------------------------------------------------------------------ ilan


class ListingCreate(BaseModel):
    cafeteria_id: uuid.UUID
    name: Name
    description: OptText500 = None
    allergens: OptText300 = None
    normal_price: Decimal = Field(gt=0, le=10000, max_digits=7, decimal_places=2)
    total_portions: int = Field(ge=1, le=2000)
    pickup_start: time = Field(description="Türkiye saati (bugün), ör. 19:00")
    pickup_end: time = Field(description="Türkiye saati (bugün), ör. 19:45")
    portion_weight_kg: Decimal | None = Field(
        None,
        gt=0,
        le=5,
        max_digits=5,
        decimal_places=3,
        description="Ölçüldüyse girilir; boşsa sistem ayarındaki tahmini değer kullanılır",
    )


class AddPortions(BaseModel):
    count: int = Field(ge=1, le=500)


class CafeteriaBrief(ORM):
    id: uuid.UUID
    name: str
    location: str | None


class ListingOut(ORM):
    id: uuid.UUID
    cafeteria: CafeteriaBrief
    name: str
    description: str | None
    allergens: str | None
    normal_price: Decimal
    discount_rate: Decimal
    discounted_price: Decimal
    remaining_portions: int
    pickup_start: datetime
    pickup_end: datetime
    status: ListingStatus


class ReservationCounts(BaseModel):
    reserved: int
    picked_up: int
    expired: int
    cancelled: int


class StaffListingOut(ListingOut):
    total_portions: int
    portion_weight_kg: Decimal
    portion_weight_measured: bool
    closed_at: datetime | None
    counts: ReservationCounts


class StaffContextOut(BaseModel):
    cafeterias: list[CafeteriaOut]
    discount_rate: int
    default_portion_weight_kg: float


# ------------------------------------------------------------------ rezervasyon


class ReservationCreate(BaseModel):
    listing_id: uuid.UUID


class ListingBrief(ORM):
    id: uuid.UUID
    name: str
    cafeteria: CafeteriaBrief
    pickup_start: datetime
    pickup_end: datetime


class ReservationOut(ORM):
    id: uuid.UUID
    status: ReservationStatus
    listing: ListingBrief
    normal_price_snapshot: Decimal
    price_snapshot: Decimal
    reserved_at: datetime
    expires_at: datetime
    picked_up_at: datetime | None
    cancelled_at: datetime | None
    cancel_reason: CancelReason | None


class MyReservationsOut(BaseModel):
    server_time: datetime  # arayüz geri sayımı sunucu saatine göre hizalar
    active: ReservationOut | None
    history: list[ReservationOut]
    today_used: int
    daily_limit: int
    no_show: "NoShowStatusOut | None" = None


# ------------------------------------------------------------------ QR ve teslimat (S3)


class QrOut(BaseModel):
    """Öğrencinin aktif rezervasyon QR'ı. qr_payload yalnızca rastgele token içerir."""

    reservation: ReservationOut
    qr_payload: str
    manual_code: str
    server_time: datetime


class DeliveryVerify(BaseModel):
    cafeteria_id: uuid.UUID
    code: Annotated[str, StringConstraints(strip_whitespace=True, min_length=4, max_length=200)]


class DeliveryOut(BaseModel):
    """Görevli yanıtı. Teslimat türü, yemek adı ve fiyat BİLEREK yoktur (dok. §9.4)."""

    delivery_id: uuid.UUID
    delivered_at: datetime
    portions: int = 1
    message: str


class DeliveryHistoryItem(BaseModel):
    delivery_id: uuid.UUID
    delivered_at: datetime
    delivered_by: str | None


# ------------------------------------------------------------------ no-show (S5)


class RestrictionOut(ORM):
    id: uuid.UUID
    reason: str
    starts_at: datetime
    ends_at: datetime
    no_show_count: int | None
    lifted_at: datetime | None = None
    lift_note: str | None = None


class NoShowStatusOut(BaseModel):
    """Öğrenci ana sayfasındaki uyarı için: sayaç, eşik ve (varsa) aktif kısıtlama."""

    window_days: int
    threshold: int
    restriction_days: int
    count: int
    counted_at: list[datetime]
    next_drop_at: datetime | None
    restriction: RestrictionOut | None


MyReservationsOut.model_rebuild()
