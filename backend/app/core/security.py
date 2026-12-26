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
        {"sub": user_id, "iat": datetime.now(timezone.utc), "exp": expire, "type": token_type, **(extra or {})},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


def create_refresh_token(user_id: str, extra: dict | None = None) -> str:
    expire = datetime.now(timezone.utc) + timedelta(days=settings.jwt_refresh_ttl_days)
    return jwt.encode(
        {"sub": user_id, "iat": datetime.now(timezone.utc), "exp": expire, "type": "refresh", **(extra or {})},
        settings.jwt_secret,
        algorithm=settings.jwt_algorithm,
    )


def session_is_current(payload: dict, password_changed_at: datetime | None) -> bool:
    """False for sessions started before the last password change or reset."""
    return password_changed_at is None or payload.get("iat", 0) >= int(password_changed_at.timestamp())


def decode_token(token: str) -> dict | None:
    try:
        return jwt.decode(token, settings.jwt_secret, algorithms=[settings.jwt_algorithm])
    except JWTError:
        return None
