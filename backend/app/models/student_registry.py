from sqlalchemy import Boolean, String, true
from sqlalchemy.orm import Mapped, mapped_column

from app.models.base import Base, TimestampMixin, UUIDPrimaryKeyMixin


class StudentRegistry(UUIDPrimaryKeyMixin, TimestampMixin, Base):
    """Üniversitenin sağladığı resmi öğrenci listesi (CSV'den içe aktarılır).

    Öğrencinin kimlik verisi (ad, e-posta) yalnızca burada tutulur; users tablosuna kopyalanmaz.
    """

    __tablename__ = "student_registry"

    student_no: Mapped[str] = mapped_column(String(20), unique=True, nullable=False)
    full_name: Mapped[str] = mapped_column(String(150), nullable=False)
    university_email: Mapped[str] = mapped_column(String(254), unique=True, nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, server_default=true())
