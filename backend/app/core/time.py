from datetime import UTC, datetime


def utcnow() -> datetime:
    """Zaman dilimi bilgili UTC şimdiki zaman. Tüm zaman karşılaştırmaları bununla yapılır."""
    return datetime.now(UTC)
