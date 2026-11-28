"""Password hashing (bcrypt) and JWT access tokens (HS256)."""

from datetime import UTC, datetime, timedelta
from functools import lru_cache

import bcrypt
import jwt

from app.core.config import get_settings

JWT_ALGORITHM = "HS256"


def hash_password(password: str) -> str:
    rounds = get_settings().bcrypt_rounds
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt(rounds=rounds)).decode("ascii")


def verify_password(password: str, password_hash: str | None) -> bool:
    """Constant-effort check: a missing hash still costs one bcrypt comparison."""
    candidate = password_hash or _dummy_hash()
    try:
        matches = bcrypt.checkpw(password.encode("utf-8"), candidate.encode("ascii"))
    except ValueError:
        return False
    return matches and password_hash is not None


@lru_cache
def _dummy_hash() -> str:
    return hash_password("not-a-real-password")


def _secret() -> str:
    key = get_settings().jwt_secret_key
    if key is None:
        raise RuntimeError("JWT_SECRET_KEY is not configured")
    return key.get_secret_value()


def create_access_token(user_id: int) -> tuple[str, int]:
    """Return (token, expires_in_seconds)."""
    expires_in = get_settings().access_token_expire_minutes * 60
    now = datetime.now(UTC)
    payload = {"sub": str(user_id), "iat": now, "exp": now + timedelta(seconds=expires_in)}
    return jwt.encode(payload, _secret(), algorithm=JWT_ALGORITHM), expires_in


def decode_access_token(token: str) -> int | None:
    """User id from a valid, unexpired token; None for anything invalid."""
    try:
        payload = jwt.decode(
            token, _secret(), algorithms=[JWT_ALGORITHM], options={"require": ["exp", "sub"]}
        )
        return int(payload["sub"])
    except (jwt.PyJWTError, ValueError, TypeError):
        return None
