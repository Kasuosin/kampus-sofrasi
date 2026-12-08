import uuid
from datetime import datetime
from decimal import Decimal

from sqlalchemy import (
    Boolean,
    CheckConstraint,
    DateTime,
    ForeignKey,
    Index,
    Integer,
    Numeric,
    String,
    false,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from app.models.cafeteria import Cafeteria
from app.models.enums import CancelReason, ListingStatus, ReservationStatus


class MealListing(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Görevlinin kapanış öncesi girdiği kalan porsiyon ilanı (anlık arz).

    Değişmez kural: remaining_portions + (RESERVED + PICKED_UP rezervasyon sayısı) = total_portions
    """

    __tablename__ = "meal_listings"
    __table_args__ = (
        CheckConstraint(
            "remaining_portions >= 0 AND remaining_portions <= total_portions",
            name="remaining_within_total",
        ),
        CheckConstraint("total_portions > 0 AND total_portions <= 2000", name="total_range"),
        CheckConstraint("normal_price > 0", name="normal_price_positive"),
        CheckConstraint(
            "discounted_price >= 0 AND discounted_price <= normal_price", name="discount_valid"
        ),
        CheckConstraint("discount_rate >= 0 AND discount_rate <= 100", name="discount_rate_range"),
        CheckConstraint("portion_weight_kg > 0", name="weight_positive"),
        CheckConstraint("pickup_end > pickup_start", name="pickup_window"),
        Index("ix_meal_listings_cafeteria_status", "cafeteria_id", "status"),
        Index("ix_meal_listings_status_pickup_end", "status", "pickup_end"),
    )

    cafeteria_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cafeterias.id", ondelete="RESTRICT"), nullable=False
    )
    created_by: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(120), nullable=False)
    description: Mapped[str | None] = mapped_column(String(500))
    allergens: Mapped[str | None] = mapped_column(String(300))

    normal_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    # İlan anındaki sistem ayarının kopyası (ayar sonradan değişse de ilan tutarlı kalır)
    discount_rate: Mapped[Decimal] = mapped_column(Numeric(5, 2), nullable=False)
    discounted_price: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    total_portions: Mapped[int] = mapped_column(Integer, nullable=False)
    remaining_portions: Mapped[int] = mapped_column(Integer, nullable=False)

    # Önlenen israf hesabı için. measured=false → sistem ayarındaki varsayılan (TAHMİN)
    portion_weight_kg: Mapped[Decimal] = mapped_column(Numeric(5, 3), nullable=False)
    portion_weight_measured: Mapped[bool] = mapped_column(
        Boolean, nullable=False, server_default=false()
    )

    pickup_start: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    pickup_end: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    status: Mapped[ListingStatus] = mapped_column(
        str_enum(ListingStatus, "listing_status"),
        nullable=False,
        server_default=ListingStatus.ACTIVE.value,
    )
    closed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))

    cafeteria: Mapped[Cafeteria] = relationship(lazy="joined")


class Reservation(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    __tablename__ = "reservations"
    __table_args__ = (
        CheckConstraint(
            "(status = 'CANCELLED') = (cancel_reason IS NOT NULL AND cancelled_at IS NOT NULL)",
            name="cancel_consistency",
        ),
        CheckConstraint(
            "status <> 'PICKED_UP' OR picked_up_at IS NOT NULL", name="pickup_consistency"
        ),
        CheckConstraint("expires_at > reserved_at", name="expiry_after_reservation"),
        CheckConstraint(
            "NOT no_show_excused OR (status = 'EXPIRED' AND excused_at IS NOT NULL)",
            name="excuse_only_expired",
        ),
        Index("ix_reservations_status_expires", "status", "expires_at"),
        # S6: dönemsel raporlar teslim zamanına göre filtreler
        Index("ix_reservations_status_picked_up", "status", "picked_up_at"),
        Index("ix_reservations_student_reserved", "student_id", "reserved_at"),
        Index("ix_reservations_listing_status", "listing_id", "status"),
    )

    listing_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("meal_listings.id", ondelete="RESTRICT"), nullable=False
    )
    student_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="RESTRICT"), nullable=False
    )
    status: Mapped[ReservationStatus] = mapped_column(
        str_enum(ReservationStatus, "reservation_status"), nullable=False
    )
    normal_price_snapshot: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)
    price_snapshot: Mapped[Decimal] = mapped_column(Numeric(10, 2), nullable=False)

    reserved_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    picked_up_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    picked_up_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    cancelled_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    cancel_reason: Mapped[CancelReason | None] = mapped_column(
        str_enum(CancelReason, "cancel_reason")
    )
    # No-show düzeltmesi (S5): EXPIRED kayıt mazeretli sayılırsa no-show sayacından düşer.
    # Kayıt silinmez; kim, ne zaman, neden düzelttiği saklanır.
    no_show_excused: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=false())
    excused_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )
    excused_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    excuse_note: Mapped[str | None] = mapped_column(String(300))

    listing: Mapped[MealListing] = relationship(lazy="joined")
