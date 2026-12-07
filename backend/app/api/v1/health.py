from fastapi import APIRouter, HTTPException, status
from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app.deps import DbSession

router = APIRouter(prefix="/health", tags=["health"])


@router.get("")
def health() -> dict:
    """Uygulamanın ayakta olduğunu doğrular (veritabanına dokunmaz)."""
    return {"status": "ok"}


@router.get("/db")
def health_db(db: DbSession) -> dict:
    """Veritabanı bağlantısını doğrular."""
    try:
        version = db.execute(text("SHOW server_version")).scalar_one()
        tz = db.execute(text("SHOW timezone")).scalar_one()
    except SQLAlchemyError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Veritabanına bağlanılamadı",
        ) from exc
    return {"status": "ok", "database": "postgresql", "server_version": version, "timezone": tz}
