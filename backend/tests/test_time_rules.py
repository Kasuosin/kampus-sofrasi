"""Saat dilimi, gün sınırı, rezervasyon süresi ve fiyat hesabı (saf fonksiyonlar)."""

from datetime import UTC, datetime, time
from decimal import Decimal

from app.core.time import istanbul_day_bounds, istanbul_local_to_utc
from app.services.listings import discounted_price
from app.services.reservations import compute_expiry
from tests.factories import tr


def test_istanbul_day_bounds_just_before_midnight():
    # 23:59:59 TR = 20:59:59 UTC → gün TR 00:00 (önceki gün 21:00 UTC) başlar
    start, end = istanbul_day_bounds(datetime(2026, 12, 7, 20, 59, 59, tzinfo=UTC))
    assert start == datetime(2026, 12, 6, 21, 0, tzinfo=UTC)
    assert end == datetime(2026, 12, 7, 21, 0, tzinfo=UTC)


def test_istanbul_day_bounds_at_midnight_is_new_day():
    # 00:00:00 TR = 21:00 UTC → yeni gün
    start, _ = istanbul_day_bounds(datetime(2026, 12, 7, 21, 0, 0, tzinfo=UTC))
    assert start == datetime(2026, 12, 7, 21, 0, tzinfo=UTC)


def test_local_time_converted_to_utc():
    from datetime import date

    assert istanbul_local_to_utc(date(2026, 12, 7), time(19, 0)) == datetime(
        2026, 12, 7, 16, 0, tzinfo=UTC
    )


def test_expiry_counts_from_pickup_start_when_reserved_early():
    # Teslim 19:00–19:45, öğrenci 18:35'te rezerve etti → 19:15'e kadar
    exp = compute_expiry(tr(2026, 12, 7, 18, 35), tr(2026, 12, 7, 19), tr(2026, 12, 7, 19, 45), 15)
    assert exp == tr(2026, 12, 7, 19, 15)


def test_expiry_is_15_minutes_during_pickup():
    exp = compute_expiry(tr(2026, 12, 7, 19, 10), tr(2026, 12, 7, 19), tr(2026, 12, 7, 19, 45), 15)
    assert exp == tr(2026, 12, 7, 19, 25)


def test_expiry_never_exceeds_pickup_end():
    exp = compute_expiry(tr(2026, 12, 7, 19, 40), tr(2026, 12, 7, 19), tr(2026, 12, 7, 19, 45), 15)
    assert exp == tr(2026, 12, 7, 19, 45)


def test_discounted_price_rounding():
    assert discounted_price(Decimal("100.00"), Decimal("60")) == Decimal("40.00")
    assert discounted_price(Decimal("33.33"), Decimal("60")) == Decimal("13.33")  # 13.332
    assert discounted_price(Decimal("33.34"), Decimal("60")) == Decimal("13.34")  # 13.336
    assert discounted_price(Decimal("0.05"), Decimal("60")) == Decimal("0.02")
    assert discounted_price(Decimal("85.00"), Decimal("0")) == Decimal("85.00")
