"""Askıda Öğün modülü (dok. §9).

İş kuralları:
- Onaylı başvuru öğrenciye öğün AYIRMAZ; yalnızca talep etme HAKKI verir.
- Havuzdaki her öğün bir birimdir (suspended_meals). Öğrenci servis saatinde talep ettiğinde bir
  birim ALLOCATED olur ve QR üretilir. Teslimde USED; QR süresi dolar veya öğrenci iptal ederse
  birim tekrar AVAILABLE olur.
- Bu nedenle bir hakkın süresi dolduğunda iade edilecek öğün yoktur: öğünler ortak havuzdadır.
"""

import uuid
from datetime import date, datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    Date,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    false,
    func,
    text,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from app.models.cafeteria import Cafeteria
from app.models.enums import (
    ClaimStatus,
    SponsorType,
    SupportApplicationStatus,
    SuspendedMealStatus,
)


class Sponsor(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Bağışçı. İlk sürümde sisteme giriş YAPMAZ; kayıtları yönetici girer."""

    __tablename__ = "sponsors"

    name: Mapped[str] = mapped_column(String(150), nullable=False)
    type: Mapped[SponsorType] = mapped_column(str_enum(SponsorType, "sponsor_type"), nullable=False)
    # Raporlarda adı gösterilmesin isteyen bağışçı
    is_anonymous: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false())
    # En az veri: iletişim bilgisi zorunlu değil, serbest kısa not
    contact_note: Mapped[str | None] = mapped_column(String(300))
    # Gelecekteki sponsor paneli için (dok. §5.4); ilk sürümde hep boş
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))


class SuspendedMealDonation(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "suspended_meal_donations"
    __table_args__ = (
        CheckConstraint("meal_count > 0 AND meal_count <= 10000", name="meal_count_range"),
        CheckConstraint("amount_tl IS NULL OR amount_tl >= 0", name="amount_non_negative"),
    )

    sponsor_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("sponsors.id", ondelete="RESTRICT")
    )
    meal_count: Mapped[int] = mapped_column(Integer, nullable=False)
    amount_tl: Mapped[Decimal | None] = mapped_column(Numeric(12, 2))
    note: Mapped[str | None] = mapped_column(String(300))
    donated_on: Mapped[date] = mapped_column(Date, nullable=False)
    recorded_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )

    sponsor: Mapped[Sponsor | None] = relationship(lazy="joined")


class SuspendedMeal(UUIDPrimaryKeyMixin, Base):
    """Havuzdaki tek bir askıda öğün (birim). Hangi bağıştan geldiği izlenebilir."""

    __tablename__ = "suspended_meals"
    __table_args__ = (Index("ix_suspended_meals_status_created", "status", "created_at"),)

    donation_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("suspended_meal_donations.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[SuspendedMealStatus] = mapped_column(
        str_enum(SuspendedMealStatus, "suspended_meal_status"),
        nullable=False,
        server_default=SuspendedMealStatus.AVAILABLE.value,
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SupportApplication(UUIDPrimaryKeyMixin, Base):
    """Askıda Öğün başvurusu. Kayıtlar SİLİNMEZ; her yeni başvuru yeni satırdır (geçmiş korunur).

    statement (gerekçe) HASSAS veridir: yalnızca yönetici ve başvurunun sahibi görebilir.
    """

    __tablename__ = "support_applications"
    __table_args__ = (
        # Bir öğrencinin aynı anda tek "aktif" (beklemede veya onaylı) başvurusu olabilir
        Index(
            "uq_support_applications_one_active",
            "student_id",
            unique=True,
            postgresql_where=text("status IN ('PENDING', 'APPROVED')"),
        ),
        Index("ix_support_applications_status_submitted", "status", "submitted_at"),
        CheckConstraint(
            "(status = 'APPROVED') <= (valid_until IS NOT NULL)", name="approved_has_validity"
        ),
        CheckConstraint(
            "(status IN ('APPROVED', 'REJECTED')) <= (decided_at IS NOT NULL)",
            name="decision_recorded",
        ),
    )

    student_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[SupportApplicationStatus] = mapped_column(
        str_enum(SupportApplicationStatus, "support_application_status"), nullable=False
    )
    statement: Mapped[str | None] = mapped_column(String(1000))
    submitted_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    decided_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    decided_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Öğrenciye gösterilir (ret nedeni gibi); hassas bilgi yazılmamalıdır
    decision_note: Mapped[str | None] = mapped_column(String(500))
    valid_until: Mapped[date | None] = mapped_column(Date)  # bu tarih DAHİL geçerli (TR günü)
    expired_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # KVKK: gerekçe ve not, saklama süresi sonunda silinir (statement=NULL); durum ve tarihler
    # istatistik için korunur (dok. §10.4)
    anonymized_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))


class SuspendedMealClaim(UUIDPrimaryKeyMixin, Base):
    __tablename__ = "suspended_meal_claims"
    __table_args__ = (
        # Bir birim aynı anda yalnızca bir aktif/tamamlanmış talebe bağlı olabilir:
        # havuzda olmayan öğün dağıtılamaz (veritabanı güvencesi)
        Index(
            "uq_suspended_meal_claims_unit_active",
            "suspended_meal_id",
            unique=True,
            postgresql_where=text("status IN ('CLAIMED', 'USED')"),
        ),
        Index("ix_suspended_meal_claims_status_expires", "status", "expires_at"),
        # S6: dönemsel raporlar kullanım zamanına göre filtreler
        Index("ix_suspended_meal_claims_status_used", "status", "used_at"),
        Index("ix_suspended_meal_claims_student_claimed", "student_id", "claimed_at"),
        CheckConstraint("expires_at > claimed_at", name="expiry_after_claim"),
        CheckConstraint("status <> 'USED' OR used_at IS NOT NULL", name="used_consistency"),
    )

    suspended_meal_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("suspended_meals.id", ondelete="RESTRICT"), nullable=False
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    cafeteria_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cafeterias.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[ClaimStatus] = mapped_column(
        str_enum(ClaimStatus, "claim_status"), nullable=False
    )
    claimed_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    used_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    cafeteria: Mapped[Cafeteria] = relationship(lazy="joined")
