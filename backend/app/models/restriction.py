import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKeyMixin, str_enum
from app.models.enums import RestrictionReason


class UserRestriction(UUIDPrimaryKeyMixin, Base):
    """İndirimli rezervasyon kısıtlaması (dok. §10.2). Askıda Öğün'ü ETKİLEMEZ.

    Kayıtlar silinmez; yönetici kaldırırsa lifted_* doldurulur (geçmiş korunur).
    """

    __tablename__ = "user_restrictions"
    __table_args__ = (
        CheckConstraint("ends_at > starts_at", name="period_order"),
        CheckConstraint("(lifted_at IS NULL) = (lifted_by IS NULL)", name="lift_consistency"),
        Index("ix_user_restrictions_user_ends", "user_id", "ends_at"),
    )

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    reason: Mapped[RestrictionReason] = mapped_column(
        str_enum(RestrictionReason, "restriction_reason"), nullable=False
    )
    starts_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    ends_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    # Otomatik kısıtlamada eşiği aşan no-show sayısı (bilgi amaçlı)
    no_show_count: Mapped[int | None] = mapped_column()
    created_by: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL")
    )  # NULL = sistem
    note: Mapped[str | None] = mapped_column(String(300))
    lifted_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    lifted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    lift_note: Mapped[str | None] = mapped_column(String(300))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
