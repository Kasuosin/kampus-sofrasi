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
    PASSWORD_RESET = "PASSWORD_RESET"  # noqa: S105 - parola değil, iptal nedeni adı


class VerificationPurpose(StrEnum):
    REGISTER = "REGISTER"
    PASSWORD_RESET = "PASSWORD_RESET"  # noqa: S105 - parola değil, işlem türü adı


class ListingStatus(StrEnum):
    ACTIVE = "ACTIVE"  # rezerve edilebilir porsiyon var
    SOLD_OUT = "SOLD_OUT"  # kalan 0; iade gelirse tekrar ACTIVE olur
    CLOSED = "CLOSED"  # teslim süresi bitti veya görevli kapattı


class ReservationStatus(StrEnum):
    RESERVED = "RESERVED"
    PICKED_UP = "PICKED_UP"
    CANCELLED = "CANCELLED"
    EXPIRED = "EXPIRED"  # süresi içinde teslim alınmadı (no-show)


class QrKind(StrEnum):
    RESERVATION = "RESERVATION"
    SUSPENDED_MEAL = "SUSPENDED_MEAL"  # S4: askıda öğün QR'ı


class SupportApplicationStatus(StrEnum):
    PENDING = "PENDING"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXPIRED = "EXPIRED"  # onayın geçerlilik tarihi geçti (zamanlayıcı)


class SponsorType(StrEnum):
    INDIVIDUAL = "INDIVIDUAL"
    CORPORATE = "CORPORATE"


class SuspendedMealStatus(StrEnum):
    AVAILABLE = "AVAILABLE"  # havuzda
    ALLOCATED = "ALLOCATED"  # bir öğrencinin aktif talebine ayrıldı (QR süresi boyunca)
    USED = "USED"  # teslim edildi


class ClaimStatus(StrEnum):
    CLAIMED = "CLAIMED"  # QR aktif
    USED = "USED"
    EXPIRED = "EXPIRED"  # QR süresi doldu → öğün havuza döner (no-show SAYILMAZ)
    CANCELLED = "CANCELLED"  # öğrenci iptal etti → öğün havuza döner


class RestrictionReason(StrEnum):
    NO_SHOW_LIMIT = "NO_SHOW_LIMIT"  # otomatik: penceredeki no-show sayısı eşiğe ulaştı
    MANUAL = "MANUAL"  # yönetici


class CancelReason(StrEnum):
    STUDENT = "STUDENT"  # günlük limite SAYILIR
    STAFF = "STAFF"  # sayılmaz
    ADMIN = "ADMIN"  # sayılmaz
    LISTING_CLOSED = "LISTING_CLOSED"  # sayılmaz
