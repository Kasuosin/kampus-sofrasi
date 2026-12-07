"""SQLAlchemy modelleri. Alembic'in görmesi için her yeni model burada içe aktarılmalıdır."""

from app.models.audit_log import AuditLog
from app.models.auth_tokens import EmailVerification, RefreshToken
from app.models.base import Base
from app.models.cafeteria import Cafeteria, StaffAssignment
from app.models.enums import (
    CancelReason,
    ListingStatus,
    QrKind,
    ReservationStatus,
    RevokeReason,
    UserRole,
    UserStatus,
    VerificationPurpose,
)
from app.models.meal import MealListing, Reservation
from app.models.qr import QrToken
from app.models.student_registry import StudentRegistry
from app.models.system_setting import SystemSetting
from app.models.user import User

__all__ = [
    "AuditLog",
    "Base",
    "Cafeteria",
    "CancelReason",
    "EmailVerification",
    "ListingStatus",
    "MealListing",
    "QrKind",
    "QrToken",
    "RefreshToken",
    "Reservation",
    "ReservationStatus",
    "RevokeReason",
    "StaffAssignment",
    "StudentRegistry",
    "SystemSetting",
    "User",
    "UserRole",
    "UserStatus",
    "VerificationPurpose",
]
