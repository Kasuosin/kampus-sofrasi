import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Index, Integer, String, func, text
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, UUIDPrimaryKeyMixin, str_enum
from app.models.enums import RevokeReason, VerificationPurpose


class EmailVerification(UUIDPrimaryKeyMixin, Base):
    """E-postaya gönderilen doğrulama kodları. Kod düz metin saklanmaz (HMAC-SHA256).

    - REGISTER: hesap henüz yoktur → öğrenci listesindeki satıra (registry_id) bağlıdır.
    - PASSWORD_RESET: mevcut hesaba (user_id) bağlıdır; görevli/yönetici için de çalışır.
    """

    __tablename__ = "email_verifications"
    __table_args__ = (
        CheckConstraint("attempts >= 0", name="attempts_non_negative"),
        CheckConstraint("num_nonnulls(registry_id, user_id) = 1", name="exactly_one_subject"),
        Index("ix_email_verifications_registry_created", "registry_id", "created_at"),
        Index("ix_email_verifications_user_created", "user_id", "created_at"),
    )

    registry_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("student_registry.id", ondelete="CASCADE")
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(ForeignKey("users.id", ondelete="CASCADE"))
    purpose: Mapped[VerificationPurpose] = mapped_column(
        str_enum(VerificationPurpose, "verification_purpose"), nullable=False
    )
    code_hash: Mapped[str] = mapped_column(String(64), nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    attempts: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))
    consumed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )


class RefreshToken(UUIDPrimaryKeyMixin, Base):
    """Refresh token kayıtları (yalnızca SHA-256 özeti). Her yenilemede döndürülür (rotation)."""

    __tablename__ = "refresh_tokens"
    __table_args__ = (Index("ix_refresh_tokens_user_id", "user_id"),)

    user_id: Mapped[uuid.UUID] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"), nullable=False
    )
    token_hash: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    revoked_reason: Mapped[RevokeReason | None] = mapped_column(
        str_enum(RevokeReason, "revoke_reason")
    )
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
