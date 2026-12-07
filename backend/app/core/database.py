"""SQLAlchemy (senkron) motor ve oturum yönetimi."""

from collections.abc import Generator

from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker

from app.core.config import get_settings

engine = create_engine(
    get_settings().database_url,
    pool_pre_ping=True,
    connect_args={
        # Tüm zamanlar UTC saklanır; arayüz Europe/Istanbul'a çevirir.
        "options": "-c timezone=UTC",
        # Bağlantı kurulamazsa istek sonsuza kadar beklemesin
        "connect_timeout": 10,
    },
)

SessionLocal = sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db() -> Generator[Session, None, None]:
    """FastAPI bağımlılığı: istek başına bir oturum açar ve kapatır."""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()
