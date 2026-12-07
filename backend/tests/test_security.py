from datetime import timedelta

import jwt
import pytest

from app.core.config import get_settings
from app.core.security import (
    JWT_ALGORITHM,
    create_access_token,
    decode_access_token,
    generate_opaque_token,
    generate_verification_code,
    hash_password,
    hash_verification_code,
    verify_password,
)
from app.core.time import utcnow


def test_password_hash_is_argon2_and_verifies():
    h = hash_password("Guclu-Parola-2026")
    assert h.startswith("$argon2id$")
    assert "Guclu-Parola-2026" not in h
    assert verify_password("Guclu-Parola-2026", h)
    assert not verify_password("yanlis-parola", h)


def test_same_password_produces_different_hashes():
    assert hash_password("ayni-parola-123") != hash_password("ayni-parola-123")


def test_verify_password_without_hash_returns_false():
    assert verify_password("herhangi", None) is False


def test_access_token_roundtrip():
    token, expires_in = create_access_token(__import__("uuid").UUID(int=1), "student")
    payload = decode_access_token(token)
    assert payload["role"] == "student"
    assert payload["type"] == "access"
    assert expires_in == get_settings().access_token_minutes * 60


def test_expired_access_token_rejected():
    now = utcnow()
    token = jwt.encode(
        {
            "sub": "x",
            "type": "access",
            "iat": now - timedelta(hours=1),
            "exp": now - timedelta(minutes=1),
        },
        get_settings().secret_key,
        algorithm=JWT_ALGORITHM,
    )
    with pytest.raises(jwt.ExpiredSignatureError):
        decode_access_token(token)


def test_token_signed_with_other_key_rejected():
    now = utcnow()
    token = jwt.encode(
        {"sub": "x", "type": "access", "iat": now, "exp": now + timedelta(minutes=5)},
        "baska-bir-anahtar-baska-bir-anahtar-123",
        algorithm=JWT_ALGORITHM,
    )
    with pytest.raises(jwt.InvalidSignatureError):
        decode_access_token(token)


def test_alg_none_token_rejected():
    now = utcnow()
    token = jwt.encode(
        {"sub": "x", "type": "access", "iat": now, "exp": now + timedelta(minutes=5)},
        key=None,
        algorithm="none",
    )
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)


def test_wrong_token_type_rejected():
    now = utcnow()
    token = jwt.encode(
        {"sub": "x", "type": "refresh", "iat": now, "exp": now + timedelta(minutes=5)},
        get_settings().secret_key,
        algorithm=JWT_ALGORITHM,
    )
    with pytest.raises(jwt.InvalidTokenError):
        decode_access_token(token)


def test_verification_code_format_and_scope():
    code = generate_verification_code()
    assert len(code) == 6 and code.isdigit()
    # Aynı kod farklı kayıt için farklı özet üretir; özet kodu içermez
    a = hash_verification_code(code, "kayit-a:REGISTER")
    b = hash_verification_code(code, "kayit-b:REGISTER")
    assert a != b and code not in a


def test_opaque_tokens_are_unique_and_long():
    tokens = {generate_opaque_token() for _ in range(1000)}
    assert len(tokens) == 1000
    assert all(len(t) >= 43 for t in tokens)  # 32 bayt → 43 karakter base64url
