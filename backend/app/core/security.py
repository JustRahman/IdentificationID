from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

from app.core.config import settings

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


def create_access_token(
    user_id: str,
    token_type: str = "access",
    ttl_hours: float | None = None,
    extra: dict | None = None,
) -> str:
    if ttl_hours is not None:
        expire = datetime.now(timezone.utc) + timedelta(hours=ttl_hours)
    else:
        expire = datetime.now(timezone.utc) + timedelta(minutes=settings.jwt_access_ttl_min)
    return jwt.encode(
        {"sub": user_id, "exp": expire, "type": token_type, **(extra or {})},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(user_id: str, extra: dict | None = None) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.jwt_refresh_ttl_days)
    return jwt.encode(
        {"sub": user_id, "exp": expire, "type": "refresh", **(extra or {})},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


def session_tokens(user, mfa: bool = False) -> dict:
    """Access and refresh token tied to the user's current session version."""
    extra = {"sv": user.session_version, **({"mfa": True} if mfa else {})}
    return {
        "access_token": create_access_token(str(user.id), extra=extra),
        "refresh_token": create_refresh_token(str(user.id), extra=extra),
    }


def session_is_current(payload: dict, session_version: int) -> bool:
    """False for sessions started before the last password change or reset.

    Tokens from before versions existed have none and count as 0.
    """
    return payload.get("sv", 0) == session_version


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError:
        return None
