"""S2+ testleri için yardımcılar: sahte saat, hızlı kayıt oluşturma ve değişmez kural kontrolü."""

from datetime import UTC, datetime, timedelta
from decimal import Decimal

from sqlalchemy import func, select

from app.core.security import create_access_token, hash_password
from app.core.time import TR_TZ
from app.models import (
    Cafeteria,
    ListingStatus,
    MealListing,
    Reservation,
    ReservationStatus,
    StaffAssignment,
    StudentRegistry,
    User,
    UserRole,
    UserStatus,
)

_HASH = hash_password("Guclu-Parola-2026")  # argon2 yavaş: testlerde bir kez hesaplanır


class FakeClock:
    """app.core.time.utcnow yerine geçer; servisler zamanı buradan alır."""

    def __init__(self, now: datetime):
        self.now = now

    def __call__(self) -> datetime:
        return self.now

    def advance(self, **kwargs) -> None:
        self.now += timedelta(**kwargs)

    def set_istanbul(self, year, month, day, hour, minute=0, second=0) -> None:
        self.now = datetime(year, month, day, hour, minute, second, tzinfo=TR_TZ).astimezone(UTC)


def tr(year, month, day, hour, minute=0) -> datetime:
    """Türkiye yerel saatini UTC'ye çevirir (test okunabilirliği için)."""
    return datetime(year, month, day, hour, minute, tzinfo=TR_TZ).astimezone(UTC)


def make_cafeteria(db, name="Örnek Yemekhane A", active=True) -> Cafeteria:
    c = Cafeteria(name=name, location="Örnek Kampüs", is_active=active)
    db.add(c)
    db.commit()
    return c


def make_staff(db, email="gorevli@example.edu.tr", cafeterias=(), role=UserRole.STAFF) -> User:
    u = User(
        role=role,
        status=UserStatus.ACTIVE,
        email=email,
        full_name="Görevli Test",
        password_hash=_HASH,
    )
    db.add(u)
    db.flush()
    for c in cafeterias:
        db.add(StaffAssignment(user_id=u.id, cafeteria_id=c.id))
    db.commit()
    return u


def make_student(db, student_no="9990000001") -> User:
    reg = StudentRegistry(
        student_no=student_no,
        full_name=f"Öğrenci {student_no[-3:]}",
        university_email=f"s{student_no}@ogr.deu.edu.tr",
    )
    db.add(reg)
    db.flush()
    u = User(
        role=UserRole.STUDENT,
        status=UserStatus.ACTIVE,
        registry_id=reg.id,
        password_hash=_HASH,
        email_verified_at=datetime.now(UTC),
    )
    db.add(u)
    db.commit()
    return u


def token(user: User) -> dict:
    """Giriş akışını atlayarak geçerli bir access token üretir (hız için)."""
    t, _ = create_access_token(user.id, user.role.value, user.token_version)
    return {"Authorization": f"Bearer {t}"}


def make_listing(
    db,
    cafeteria: Cafeteria,
    staff: User,
    *,
    portions=5,
    start: datetime,
    end: datetime,
    normal_price=Decimal("100.00"),
    status=ListingStatus.ACTIVE,
) -> MealListing:
    listing = MealListing(
        cafeteria_id=cafeteria.id,
        created_by=staff.id,
        name="Kuru fasulye + pilav",
        normal_price=normal_price,
        discount_rate=Decimal("60"),
        discounted_price=(normal_price * Decimal("0.4")).quantize(Decimal("0.01")),
        total_portions=portions,
        remaining_portions=portions if status != ListingStatus.SOLD_OUT else 0,
        portion_weight_kg=Decimal("0.4"),
        pickup_start=start,
        pickup_end=end,
        status=status,
    )
    db.add(listing)
    db.commit()
    return listing


def assert_invariant(db, listing_id) -> None:
    """remaining + (RESERVED + PICKED_UP) == total  ve  0 <= remaining <= total"""
    db.expire_all()
    listing = db.get(MealListing, listing_id)
    held = db.scalar(
        select(func.count()).where(
            Reservation.listing_id == listing_id,
            Reservation.status.in_([ReservationStatus.RESERVED, ReservationStatus.PICKED_UP]),
        )
    )
    assert listing.remaining_portions + held == listing.total_portions, (
        f"tutarsız: kalan={listing.remaining_portions} tutulan={held} "
        f"toplam={listing.total_portions}"
    )
    assert 0 <= listing.remaining_portions <= listing.total_portions
