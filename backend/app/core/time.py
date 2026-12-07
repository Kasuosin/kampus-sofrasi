"""Zaman yardımcıları.

Kurallar (dok. §8.4):
- Veritabanında tüm zamanlar TIMESTAMPTZ olarak saklanır; uygulama içinde her zaman zaman dilimi
  bilgili (aware) UTC datetime kullanılır.
- "Gün" kavramı (günlük limit vb.) Türkiye saatine (Europe/Istanbul) göredir:
  gün 00:00 TR'de başlar.
- İş kuralları şimdiki zamanı veritabanının now() fonksiyonundan değil utcnow()'dan alır; böylece
  testlerde zaman sabitlenebilir ve SQL ile Python aynı "şimdi"yi kullanır.
"""

from datetime import UTC, date, datetime, time, timedelta
from zoneinfo import ZoneInfo

TR_TZ = ZoneInfo("Europe/Istanbul")


def utcnow() -> datetime:
    """Zaman dilimi bilgili UTC şimdiki zaman."""
    return datetime.now(UTC)


def istanbul_today(moment: datetime | None = None) -> date:
    return (moment or utcnow()).astimezone(TR_TZ).date()


def istanbul_day_bounds(moment: datetime) -> tuple[datetime, datetime]:
    """moment'in düştüğü Türkiye gününün [başlangıç, bitiş) aralığını UTC olarak döndürür."""
    day = moment.astimezone(TR_TZ).date()
    start = datetime.combine(day, time.min, tzinfo=TR_TZ)
    end = datetime.combine(day + timedelta(days=1), time.min, tzinfo=TR_TZ)
    return start.astimezone(UTC), end.astimezone(UTC)


def istanbul_local_to_utc(day: date, clock: time) -> datetime:
    """Türkiye yerel tarih + saatini UTC'ye çevirir (ör. görevlinin girdiği 19:00)."""
    return datetime.combine(day, clock, tzinfo=TR_TZ).astimezone(UTC)
