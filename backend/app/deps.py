"""Ortak FastAPI bağımlılıkları: veritabanı oturumu, aktif kullanıcı ve rol kontrolü."""

import uuid
from collections.abc import Callable
from typing import Annotated

import jwt
from fastapi import Depends, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db
from app.core.errors import AppError
from app.core.ratelimit import LIMITS, limiter
from app.core.security import decode_access_token
from app.models import User, UserRole
from app.services import audit
from app.services.auth import ensure_user_can_act
from app.services.email import EmailSender, get_email_sender

DbSession = Annotated[Session, Depends(get_db)]
Mailer = Annotated[EmailSender, Depends(get_email_sender)]

_bearer = HTTPBearer(auto_error=False)

_UNAUTHORIZED_HEADERS = {"WWW-Authenticate": "Bearer"}


def client_ip(request: Request) -> str | None:
    """İstemci IP'si. Uygulama ters vekil sunucu arkasındaysa TRUST_PROXY_HEADERS=true ile
    X-Forwarded-For'daki ilk adres kullanılır. Doğrudan erişimde bu başlık sahtelenebileceği için
    varsayılan KAPALIDIR."""
    if get_settings().trust_proxy_headers:
        forwarded = request.headers.get("x-forwarded-for")
        if forwarded:
            return forwarded.split(",")[0].strip()[:45]
    return request.client.host if request.client else None


def rate_limit(bucket: str):
    """IP bazlı hız sınırı bağımlılığı (core/ratelimit.py LIMITS). Aşılırsa 429 + Retry-After.
    Yeni bir engelleme dönemi başladığında şüpheli işlem olarak kaydedilir."""

    def _dep(request: Request, db: DbSession) -> None:
        if not get_settings().rate_limit_enabled:
            return
        limit, window = LIMITS[bucket]  # istek anında okunur (testlerde değiştirilebilir)
        ip = client_ip(request) or "unknown"
        retry, new_block = limiter.hit(bucket, ip, limit, window)
        if retry is None:
            return
        if new_block:
            audit.record(
                db,
                "RATE_LIMITED",
                details={"bucket": bucket, "limit": limit, "window_seconds": window},
                ip_address=ip,
            )
            db.commit()
        raise AppError(
            429,
            "rate_limited",
            f"Çok fazla istek gönderildi. Lütfen {retry} saniye sonra tekrar deneyin.",
            {"Retry-After": str(retry)},
        )

    return Depends(_dep)


def get_current_user(
    db: DbSession,
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
) -> User:
    """Access token'ı doğrular ve kullanıcının HER İSTEKTE hâlâ yetkili olduğunu kontrol eder.

    Askıya alınan, devre dışı bırakılan veya öğrenci kaydı pasifleşen kullanıcı, elindeki token'ın
    süresi dolmasını beklemeden erişimini kaybeder.
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise AppError(401, "not_authenticated", "Giriş yapmanız gerekiyor.", _UNAUTHORIZED_HEADERS)
    try:
        payload = decode_access_token(credentials.credentials)
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, ValueError, KeyError) as exc:
        raise AppError(
            401, "invalid_token", "Oturum geçersiz veya süresi dolmuş.", _UNAUTHORIZED_HEADERS
        ) from exc

    user = db.get(User, user_id)
    if user is None:
        raise AppError(401, "invalid_token", "Oturum geçersiz.", _UNAUTHORIZED_HEADERS)
    if payload.get("ver", 0) != user.token_version:
        # Parola değiştirildi: bu token'dan önce açılmış tüm oturumlar geçersiz
        raise AppError(
            401,
            "invalid_token",
            "Oturumunuz sonlandırıldı. Lütfen tekrar giriş yapın.",
            _UNAUTHORIZED_HEADERS,
        )
    ensure_user_can_act(user)
    return user


CurrentUser = Annotated[User, Depends(get_current_user)]


def require_roles(*roles: UserRole) -> Callable[[User], User]:
    """Belirtilen rollerden birine sahip olmayan kullanıcıya 403 döner."""

    def _checker(user: CurrentUser) -> User:
        if user.role not in roles:
            raise AppError(403, "forbidden", "Bu işlem için yetkiniz yok.")
        return user

    return _checker


StudentUser = Annotated[User, Depends(require_roles(UserRole.STUDENT))]
StaffUser = Annotated[User, Depends(require_roles(UserRole.STAFF))]
AdminUser = Annotated[User, Depends(require_roles(UserRole.ADMIN))]
