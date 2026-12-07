import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, Integer, String, text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin, str_enum
from app.models.enums import UserRole, UserStatus
from app.models.student_registry import StudentRegistry


class User(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Sisteme giriş yapan hesaplar.

    Öğrenci hesabı yalnızca e-posta doğrulandıktan sonra oluşturulur. Öğrencinin ad ve e-postası
    student_registry'den okunur (kişisel veri tekrarlanmaz); görevli/yönetici için burada tutulur.
    """

    __tablename__ = "users"
    __table_args__ = (
        CheckConstraint(
            "(role = 'student' AND registry_id IS NOT NULL AND email IS NULL AND full_name IS NULL)"
            " OR "
            "(role <> 'student' AND registry_id IS NULL AND email IS NOT NULL"
            " AND full_name IS NOT NULL)",
            name="identity_by_role",
        ),
        CheckConstraint("failed_login_attempts >= 0", name="failed_login_attempts_non_negative"),
    )

    role: Mapped[UserRole] = mapped_column(str_enum(UserRole, "user_role"), nullable=False)
    status: Mapped[UserStatus] = mapped_column(
        str_enum(UserStatus, "user_status"),
        nullable=False,
        server_default=UserStatus.ACTIVE.value,
    )
    # Görevli/yönetici: e-posta küçük harfe çevrilerek saklanır
    email: Mapped[str | None] = mapped_column(String(254), unique=True)
    full_name: Mapped[str | None] = mapped_column(String(150))
    registry_id: Mapped[uuid.UUID | None] = mapped_column(
        ForeignKey("student_registry.id", ondelete="RESTRICT"), unique=True
    )
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)

    email_verified_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    failed_login_attempts: Mapped[int] = mapped_column(
        Integer, nullable=False, server_default=text("0")
    )
    locked_until: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    last_login_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    # Parola değişince artırılır: eski access token'lar süreleri dolmadan geçersizleşir
    token_version: Mapped[int] = mapped_column(Integer, nullable=False, server_default=text("0"))

    student_record: Mapped[StudentRegistry | None] = relationship(lazy="joined")

    @property
    def display_name(self) -> str:
        return self.student_record.full_name if self.student_record else (self.full_name or "")

    @property
    def contact_email(self) -> str:
        return self.student_record.university_email if self.student_record else (self.email or "")
