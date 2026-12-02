"""Password hashing and JWT helpers."""

from __future__ import annotations

from datetime import datetime, timedelta, timezone
import base64
import hashlib
from typing import Any
from uuid import uuid4

from jose import JWTError, jwt
from passlib.context import CryptContext
from cryptography.fernet import Fernet, InvalidToken

from app.core.config.settings import get_settings
from app.core.constants import PASSWORD_HASH_SCHEME, TOKEN_TYPE_ACCESS, TOKEN_TYPE_REFRESH

_settings = get_settings()

pwd_context = CryptContext(schemes=[PASSWORD_HASH_SCHEME], deprecated="auto")


def _build_fernet() -> Fernet:
    key_material = hashlib.sha256(_settings.jwt_secret_key.encode("utf-8")).digest()
    key = base64.urlsafe_b64encode(key_material)
    return Fernet(key)


class TokenError(ValueError):
    """Raised when a token cannot be created or decoded."""


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plain-text password against a stored hash."""

    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """Hash a password with the configured algorithm."""

    return pwd_context.hash(password)


def create_token(*, subject: str, token_type: str, expires_delta: timedelta, extra_claims: dict[str, Any] | None = None) -> str:
    """Create a signed JWT with the provided claims."""

    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "jti": str(uuid4()),
        "iat": int(now.timestamp()),
        "nbf": int(now.timestamp()),
        "exp": int((now + expires_delta).timestamp()),
        "iss": _settings.app_name,
    }
    if extra_claims:
        payload.update(extra_claims)

    return jwt.encode(payload, _settings.jwt_secret_key, algorithm=_settings.jwt_algorithm)


def create_access_token(subject: str, extra_claims: dict[str, Any] | None = None) -> str:
    """Create an access token for the given subject."""

    return create_token(
        subject=subject,
        token_type=TOKEN_TYPE_ACCESS,
        expires_delta=timedelta(minutes=_settings.access_token_expire_minutes),
        extra_claims=extra_claims,
    )


def create_refresh_token(subject: str, extra_claims: dict[str, Any] | None = None) -> str:
    """Create a refresh token for the given subject."""

    return create_token(
        subject=subject,
        token_type=TOKEN_TYPE_REFRESH,
        expires_delta=timedelta(days=_settings.refresh_token_expire_days),
        extra_claims=extra_claims,
    )


def decode_token(token: str) -> dict[str, Any]:
    """Decode a JWT and return its claims."""

    try:
        payload = jwt.decode(token, _settings.jwt_secret_key, algorithms=[_settings.jwt_algorithm])
    except JWTError as exc:  # pragma: no cover - defensive mapping
        raise TokenError("Invalid token") from exc

    token_type = payload.get("type")
    if token_type not in {TOKEN_TYPE_ACCESS, TOKEN_TYPE_REFRESH}:
        raise TokenError("Unsupported token type")

    return payload


def encrypt_value(value: str) -> str:
    """Encrypt a sensitive value for storage."""

    return _build_fernet().encrypt(value.encode("utf-8")).decode("utf-8")


def decrypt_value(value: str) -> str:
    """Decrypt a previously encrypted sensitive value."""

    try:
        return _build_fernet().decrypt(value.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:  # pragma: no cover - defensive mapping
        raise TokenError("Invalid encrypted payload") from exc
