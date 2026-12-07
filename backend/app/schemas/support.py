import uuid
from datetime import date, datetime, time
from decimal import Decimal
from typing import Annotated

from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints

from app.models import (
    ClaimStatus,
    SponsorType,
    SupportApplicationStatus,
    UserRole,
    UserStatus,
)

Text = Annotated[str, StringConstraints(strip_whitespace=True, max_length=1000)]
Short = Annotated[str, StringConstraints(strip_whitespace=True, max_length=500)]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=2, max_length=150)]


class ORM(BaseModel):
    model_config = ConfigDict(from_attributes=True)


# ------------------------------------------------------------------ öğrenci


class ApplicationCreate(BaseModel):
    # İsteğe bağlı ve kısa; belge, gelir veya sağlık bilgisi İSTENMEZ (KVKK – en az veri)
    statement: Text | None = None


class MyApplicationOut(ORM):
    """Öğrencinin KENDİ başvurusu (kendi gerekçesi dahil)."""

    id: uuid.UUID
    status: SupportApplicationStatus
    statement: str | None
    submitted_at: datetime
    decided_at: datetime | None
    decision_note: str | None
    valid_until: date | None
    anonymized_at: datetime | None = None  # KVKK: gerekçe saklama süresi sonunda silindi


class ServiceWindowOut(ORM):
    label: str | None
    start_time: time
    end_time: time


class SupportCafeteriaOut(BaseModel):
    id: uuid.UUID
    name: str
    location: str | None
    service_windows: list[ServiceWindowOut]
    open_now: bool


class ClaimCreate(BaseModel):
    cafeteria_id: uuid.UUID


class ClaimOut(ORM):
    id: uuid.UUID
    status: ClaimStatus
    cafeteria_id: uuid.UUID
    cafeteria_name: str
    claimed_at: datetime
    expires_at: datetime
    used_at: datetime | None


class SupportMeOut(BaseModel):
    server_time: datetime
    applications: list[MyApplicationOut]
    eligible_until: date | None
    active_claim: ClaimOut | None
    last_claim: ClaimOut | None
    today_used: int
    daily_limit: int
    pool_has_meals: bool


class ClaimQrOut(BaseModel):
    claim: ClaimOut
    qr_payload: str
    manual_code: str
    server_time: datetime


# ------------------------------------------------------------------ yönetici: başvurular


class AdminApplicationRow(BaseModel):
    """Liste görünümü: gerekçe metni YOK (yalnızca var/yok bilgisi)."""

    id: uuid.UUID
    status: SupportApplicationStatus
    student_no: str
    student_name: str
    has_statement: bool
    submitted_at: datetime
    decided_at: datetime | None
    valid_until: date | None
    anonymized_at: datetime | None = None


class AdminApplicationDetail(AdminApplicationRow):
    statement: str | None
    decision_note: str | None


class ApproveRequest(BaseModel):
    valid_until: date | None = Field(None, description="Boşsa akademik dönem sonu (sistem ayarı)")
    note: Short | None = None


class RejectRequest(BaseModel):
    note: Short | None = Field(None, description="Öğrenciye gösterilir; hassas bilgi yazmayın")


# ------------------------------------------------------------------ yönetici: havuz


class SponsorCreate(BaseModel):
    name: Name
    type: SponsorType
    is_anonymous: bool = False
    contact_note: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None
    ) = None


class SponsorUpdate(BaseModel):
    name: Name | None = None
    type: SponsorType | None = None
    is_anonymous: bool | None = None
    contact_note: (
        Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None
    ) = None


class SponsorOut(ORM):
    id: uuid.UUID
    name: str
    type: SponsorType
    is_anonymous: bool
    contact_note: str | None


class DonationCreate(BaseModel):
    sponsor_id: uuid.UUID | None = Field(None, description="Boşsa anonim bağış")
    meal_count: int = Field(ge=1, le=10000)
    amount_tl: Decimal | None = Field(None, ge=0, max_digits=12, decimal_places=2)
    note: Annotated[str, StringConstraints(strip_whitespace=True, max_length=300)] | None = None
    donated_on: date | None = None


class DonationOut(BaseModel):
    id: uuid.UUID
    sponsor_name: str | None
    meal_count: int
    amount_tl: Decimal | None
    note: str | None
    donated_on: date
    created_at: datetime


class PoolOut(BaseModel):
    available: int
    allocated: int
    distributed: int


# ------------------------------------------------------------------ yönetici: yemekhane saatleri


class ServiceWindowIn(BaseModel):
    label: Annotated[str, StringConstraints(strip_whitespace=True, max_length=40)] | None = None
    start_time: time
    end_time: time


class ServiceWindowsUpdate(BaseModel):
    windows: list[ServiceWindowIn] = Field(max_length=6)


# ------------------------------------------------------------------ yönetici: kullanıcılar


class AdminUserOut(BaseModel):
    id: uuid.UUID
    role: UserRole
    status: UserStatus
    display_name: str
    email: str
    student_no: str | None
    created_at: datetime
    last_login_at: datetime | None
    cafeteria_ids: list[uuid.UUID] = []


class StaffCreate(BaseModel):
    full_name: Name
    email: EmailStr
    cafeteria_ids: list[uuid.UUID] = []


class StaffUpdate(BaseModel):
    full_name: Name | None = None
    email: EmailStr | None = None


class SuspendRequest(BaseModel):
    reason: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)]


class AuditLogOut(BaseModel):
    id: int
    created_at: datetime
    action: str
    actor_id: uuid.UUID | None
    actor_name: str | None
    entity_type: str | None
    entity_id: str | None
    details: dict | None


class AdminNoShowItem(BaseModel):
    reservation_id: uuid.UUID
    expires_at: datetime
    listing_name: str
    cafeteria_name: str
    excused: bool
    excused_at: datetime | None
    excuse_note: str | None


class AdminRestrictionItem(BaseModel):
    id: uuid.UUID
    reason: str
    starts_at: datetime
    ends_at: datetime
    no_show_count: int | None
    lifted_at: datetime | None
    lift_note: str | None
    active: bool


class AdminNoShowOut(BaseModel):
    count: int
    threshold: int
    window_days: int
    no_shows: list[AdminNoShowItem]
    restrictions: list[AdminRestrictionItem]


class NoteRequest(BaseModel):
    note: Annotated[str, StringConstraints(strip_whitespace=True, min_length=3, max_length=300)]
