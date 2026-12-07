from enum import StrEnum


class UserRole(StrEnum):
    STUDENT = "student"
    STAFF = "staff"
    ADMIN = "admin"
    # İlk sürümde kullanılmaz; gelecekteki sponsor paneli için ayrılmıştır (dok. §5.4)
    SPONSOR = "sponsor"


class UserStatus(StrEnum):
    ACTIVE = "ACTIVE"
    SUSPENDED = "SUSPENDED"
    DISABLED = "DISABLED"


class RevokeReason(StrEnum):
    ROTATED = "ROTATED"  # yenileme sırasında yeni token ile değiştirildi
    LOGOUT = "LOGOUT"
    REUSE_DETECTED = "REUSE_DETECTED"  # iptal edilmiş token tekrar kullanıldı → tüm oturumlar


class VerificationPurpose(StrEnum):
    REGISTER = "REGISTER"
    # Gelecek: parola sıfırlama aynı altyapıyı kullanacak
    PASSWORD_RESET = "PASSWORD_RESET"  # noqa: S105 - parola değil, işlem türü adı
