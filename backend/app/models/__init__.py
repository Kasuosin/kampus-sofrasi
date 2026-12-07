"""SQLAlchemy modelleri. Alembic'in görmesi için her yeni model burada içe aktarılmalıdır."""

from app.models.audit_log import AuditLog
from app.models.auth_tokens import EmailVerification, RefreshToken
from app.models.base import Base
from app.models.cafeteria import Cafeteria, CafeteriaServiceWindow, StaffAssignment
from app.models.enums import (
    CancelReason,
    ClaimStatus,
    ListingStatus,
    QrKind,
    ReservationStatus,
    RestrictionReason,
    RevokeReason,
    SponsorType,
    SupportApplicationStatus,
    SuspendedMealStatus,
    UserRole,
    UserStatus,
    VerificationPurpose,
)
from app.models.meal import MealListing, Reservation
from app.models.qr import QrToken
from app.models.restriction import UserRestriction
from app.models.student_registry import StudentRegistry
from app.models.support import (
    Sponsor,
    SupportApplication,
    SuspendedMeal,
    SuspendedMealClaim,
    SuspendedMealDonation,
)
from app.models.system_setting import SystemSetting
from app.models.user import User

__all__ = [
    "RestrictionReason",
    "UserRestriction",
    "CafeteriaServiceWindow",
    "ClaimStatus",
    "Sponsor",
    "SponsorType",
    "SupportApplication",
    "SupportApplicationStatus",
    "SuspendedMeal",
    "SuspendedMealClaim",
    "SuspendedMealDonation",
    "SuspendedMealStatus",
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
