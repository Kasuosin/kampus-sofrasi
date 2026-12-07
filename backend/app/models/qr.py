import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKeyMixin, str_enum
from app.models.enums import QrKind


class QrToken(UUIDPrimaryKeyMixin, Base):
    """Teslimat QR'ı (dok. §8.2).

    Token = HMAC-SHA256(SECRET_KEY, "qr:v1:" + nonce).
    Veritabanında token'ın KENDİSİ değil, yalnızca
    SHA-256 özeti tutulur. nonce rastgeledir; SECRET_KEY bilinmeden nonce'tan token üretilemez.
    Böylece sunucu QR'ı yeniden gösterebilir, ancak veritabanı sızıntısı tek başına QR üretmeye
    yetmez. Elle giriş için 8 karakterlik kısa kod da aynı yöntemle türetilir ve özeti saklanır.
    """

    __tablename__ = "qr_tokens"
    __table_args__ = (
        # Her QR ya bir rezervasyona ya da bir askıda öğün talebine bağlıdır (ikisine birden değil)
        CheckConstraint(
            "(kind = 'RESERVATION' AND reservation_id IS NOT NULL AND claim_id IS NULL)"
            " OR (kind = 'SUSPENDED_MEAL' AND claim_id IS NOT NULL AND reservation_id IS NULL)",
            name="subject_by_kind",
        ),
        CheckConstraint("used_at IS NULL OR used_by IS NOT NULL", name="used_by_required"),
        # Kısa kod yalnızca KULLANILABİLİR QR'lar arasında benzersiz olmalıdır (40 bit)
        Index(
            "uq_qr_tokens_active_manual_code",
            "manual_code_hash",
            unique=True,
            postgresql_where=text("used_at IS NULL AND revoked_at IS NULL"),
        ),
        Index("ix_qr_tokens_manual_code_hash", "manual_code_hash"),
    )

    kind: Mapped[QrKind] = mapped_column(str_enum(QrKind, "qr_kind"), nullable=False)
    reservation_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("reservations.id", ondelete="RESTRICT"), unique=True
    )
    claim_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("suspended_meal_claims.id", ondelete="RESTRICT"), unique=True
    )
    cafeteria_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("cafeterias.id", ondelete="RESTRICT"), nullable=False
    )
    nonce: Mapped[str] = mapped_column(String(32), nullable=False)
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    manual_code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    used_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    used_by: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="SET NULL"))
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
