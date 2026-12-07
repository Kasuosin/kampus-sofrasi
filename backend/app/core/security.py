"""Parola özetleme, JWT, rastgele token ve doğrulama kodu yardımcıları."""

import hashlib
import hmac
import secrets
import uuid
from datetime import timedelta

import jwt
from pwdlib import PasswordHash

from app.core.config import get_settings
from app.core.time import utcnow

# Argon2id (pwdlib önerilen ayarlar)
_password_hash = PasswordHash.recommended()

# Kullanıcı bulunamadığında da aynı sürede yanıt vermek için kullanılan sahte özet
# (zamanlama farkıyla hesap varlığının tespit edilmesini zorlaştırır)
_DUMMY_HASH = _password_hash.hash("dummy-password-for-timing")

JWT_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    return _password_hash.hash(password)


def verify_password(password: str, password_hash: str | None) -> bool:
    if not password_hash:
        _password_hash.verify(password, _DUMMY_HASH)
        return False
    return _password_hash.verify(password, password_hash)


def create_access_token(user_id: uuid.UUID, role: str, version: int = 0) -> tuple[str, int]:
    """Kısa ömürlü access token üretir. (token, saniye cinsinden geçerlilik) döner."""
    settings = get_settings()
    now = utcnow()
    expires = timedelta(minutes=settings.access_token_minutes)
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "ver": version,  # users.token_version: parola değişince eski token'lar geçersiz
        "iat": now,
        "exp": now + expires,
        "jti": secrets.token_hex(8),
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=JWT_ALGORITHM)
    return token, int(expires.total_seconds())


def decode_access_token(token: str) -> dict:
    """Geçersiz/süresi dolmuş token'da jwt.PyJWTError fırlatır."""
    payload = jwt.decode(
        token,
        get_settings().secret_key,
        algorithms=[JWT_ALGORITHM],
        options={"require": ["exp", "iat", "sub", "type"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Yanlış token türü")
    return payload


def generate_opaque_token() -> str:
    """Refresh token ve QR için 256 bit rastgele, URL güvenli token."""
    return secrets.token_urlsafe(32)


def sha256_hex(value: str) -> str:
    return hashlib.sha256(value.encode()).hexdigest()


def generate_verification_code() -> str:
    """6 haneli sayısal doğrulama kodu (kriptografik rastgele)."""
    return f"{secrets.randbelow(1_000_000):06d}"


def hash_verification_code(code: str, scope: str) -> str:
    """Kodu gizli anahtarla HMAC'ler.

    6 haneli kodun yalnızca 10^6 olasılığı vardır; düz SHA-256 veritabanı sızarsa saniyeler içinde
    kırılır. HMAC'te gizli anahtar bilinmeden çevrimdışı deneme yapılamaz. `scope` kodu belirli bir
    kayda bağlar (başka kaydın koduyla eşleşmez).
    """
    key = get_settings().secret_key.encode()
    return hmac.new(key, f"{scope}:{code}".encode(), hashlib.sha256).hexdigest()


def constant_time_equals(a: str, b: str) -> bool:
    return hmac.compare_digest(a.encode(), b.encode())
