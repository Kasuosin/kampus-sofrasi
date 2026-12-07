import uuid
from datetime import datetime, time

from sqlalchemy import Boolean, CheckConstraint, DateTime, ForeignKey, String, Time, func, true
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class Cafeteria(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Yemekhane tesisi. Silinmez; pasifleştirilir (geçmiş kayıtlar korunur)."""

    __tablename__ = "cafeterias"

    name: Mapped[str] = mapped_column(String(120), unique=True, nullable=False)
    location: Mapped[str | None] = mapped_column(String(200))
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=true())

    service_windows: Mapped[list["CafeteriaServiceWindow"]] = relationship(
        lazy="selectin",
        order_by="CafeteriaServiceWindow.start_time",
        cascade="all, delete-orphan",
    )


class CafeteriaServiceWindow(UUIDPrimaryKeyMixin, Base):
    """Günlük servis aralığı (Türkiye saati, her gün geçerli). Bir yemekhanenin birden fazla
    aralığı olabilir (ör. öğle ve akşam). Askıda öğün QR'ı yalnızca bu aralıklarda oluşturulur."""

    __tablename__ = "cafeteria_service_windows"
    __table_args__ = (CheckConstraint("end_time > start_time", name="window_order"),)

    cafeteria_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cafeterias.id", ondelete="CASCADE"), nullable=False, index=True
    )
    label: Mapped[str | None] = mapped_column(String(40))
    start_time: Mapped[time] = mapped_column(Time, nullable=False)
    end_time: Mapped[time] = mapped_column(Time, nullable=False)


class StaffAssignment(Base):
    """Görevli ↔ yemekhane. Görevli yalnızca atandığı yemekhanede işlem yapabilir."""

    __tablename__ = "staff_assignments"

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), primary_key=True
    )
    cafeteria_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cafeterias.id", ondelete="CASCADE"), primary_key=True
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
