from fastapi import APIRouter
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.core.config import get_settings
from app.core.errors import AppError
from app.deps import DbSession

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
def health() -> dict:
    """Uygulamanın ayakta olduğunu doğrular (veritabanına dokunmaz)."""
    return {"status": "ok"}


@router.get("/db")
def health_db(db: DbSession) -> dict:
    """Veritabanı bağlantısını doğrular.

    S6 güvenlik denetimi: herkese açık bu uç nokta sunucu sürümünü yalnızca geliştirme modunda
    (DEBUG=true) verir; üretimde sürüm bilgisi saldırgana hedef bilgisi sağlamasın.
    """
    try:
        version = db.execute(text("SHOW server_version")).scalar_one()
        tz = db.execute(text("SHOW timezone")).scalar_one()
    except SQLAlchemyError as exc:
        raise AppError(503, "database_unavailable", "Veritabanına bağlanılamadı.") from exc
    result = {"status": "ok", "database": "postgresql"}
    if get_settings().debug:
        result |= {"server_version": version, "timezone": tz}
    return result
