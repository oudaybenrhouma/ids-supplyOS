"""
Security utilities: password hashing, JWT creation/verification,
CSRF token generation, and cookie helpers.
"""
from __future__ import annotations

import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

from jose import JWTError, jwt

from app.core.config import get_settings
from app.core.errors import AuthenticationError

settings = get_settings()

# ------------------------------------------------------------------ #
# Password hashing
# Use bcrypt directly to avoid passlib/Python 3.13 compatibility issues.
# ------------------------------------------------------------------ #

try:
    import bcrypt as _bcrypt_lib

    def hash_password(plain: str) -> str:
        """Hash a plain-text password with bcrypt. Never log the return value."""
        salt = _bcrypt_lib.gensalt(rounds=12)
        return _bcrypt_lib.hashpw(plain.encode("utf-8"), salt).decode("utf-8")

    def verify_password(plain: str, hashed: str) -> bool:
        """Verify a plain-text password against a stored bcrypt hash."""
        try:
            return _bcrypt_lib.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
        except Exception:
            return False

except ImportError:
    # Fallback to passlib if bcrypt not available standalone
    from passlib.context import CryptContext
    _pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)

    def hash_password(plain: str) -> str:  # type: ignore[misc]
        return _pwd_context.hash(plain)

    def verify_password(plain: str, hashed: str) -> bool:  # type: ignore[misc]
        return _pwd_context.verify(plain, hashed)


# ------------------------------------------------------------------ #
# JWT
# ------------------------------------------------------------------ #

_ACCESS_TOKEN_TYPE = "access"
_REFRESH_TOKEN_TYPE = "refresh"


def _create_token(
    subject: str,
    token_type: str,
    expires_delta: timedelta,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject,
        "type": token_type,
        "iat": now,
        "exp": now + expires_delta,
        "jti": str(uuid.uuid4()),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_access_token(
    user_id: str,
    role: str,
    organization_id: str | None = None,
) -> str:
    extra: dict[str, Any] = {"role": role}
    if organization_id:
        extra["org_id"] = organization_id
    return _create_token(
        subject=user_id,
        token_type=_ACCESS_TOKEN_TYPE,
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
        extra_claims=extra,
    )


def create_refresh_token(user_id: str) -> str:
    return _create_token(
        subject=user_id,
        token_type=_REFRESH_TOKEN_TYPE,
        expires_delta=timedelta(days=settings.refresh_token_expire_days),
    )


def decode_access_token(token: str) -> dict[str, Any]:
    """Decode and validate an access token. Raises AuthenticationError on failure."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        if payload.get("type") != _ACCESS_TOKEN_TYPE:
            raise AuthenticationError("Invalid token type")
        return payload
    except JWTError as exc:
        raise AuthenticationError(f"Token is invalid or expired: {exc}") from exc


def decode_refresh_token(token: str) -> dict[str, Any]:
    """Decode and validate a refresh token."""
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
        )
        if payload.get("type") != _REFRESH_TOKEN_TYPE:
            raise AuthenticationError("Invalid token type")
        return payload
    except JWTError as exc:
        raise AuthenticationError(f"Refresh token is invalid or expired: {exc}") from exc


# ------------------------------------------------------------------ #
# CSRF
# ------------------------------------------------------------------ #

def generate_csrf_token() -> str:
    """Generate a cryptographically secure CSRF token."""
    return secrets.token_urlsafe(32)


def verify_csrf_token(token_from_header: str, token_from_cookie: str) -> bool:
    """Compare CSRF tokens using constant-time comparison."""
    return secrets.compare_digest(token_from_header, token_from_cookie)


# ------------------------------------------------------------------ #
# Cookie helpers
# ------------------------------------------------------------------ #

ACCESS_COOKIE_NAME = "ids_access"
REFRESH_COOKIE_NAME = "ids_refresh"
CSRF_COOKIE_NAME = "ids_csrf"


def get_cookie_kwargs(secure: bool | None = None) -> dict[str, Any]:
    """Common kwargs for set_cookie calls."""
    use_secure = secure if secure is not None else settings.cookie_secure
    return {
        "httponly": True,
        "secure": use_secure,
        "samesite": settings.cookie_samesite,
        "path": "/",
    }
