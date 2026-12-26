"""Single-use links: random token in the URL, only its SHA-256 in the database."""

import hashlib
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Optional

from sqlalchemy import select, update
from sqlalchemy.ext.asyncio import AsyncSession

from app.models.one_time_token import OneTimeToken

CLAIM = "claim"
PASSWORD_RESET = "password_reset"
TTL = {CLAIM: timedelta(days=30), PASSWORD_RESET: timedelta(hours=1)}


def _hash(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


async def revoke_all(db: AsyncSession, user_id: uuid.UUID, purpose: str) -> None:
    await db.execute(
        update(OneTimeToken)
        .where(
            OneTimeToken.user_id == user_id, OneTimeToken.purpose == purpose,
            OneTimeToken.used_at.is_(None), OneTimeToken.revoked_at.is_(None),
        )
        .values(revoked_at=datetime.now(timezone.utc))
    )


async def issue(
    db: AsyncSession, user_id: uuid.UUID, purpose: str,
    email: Optional[str] = None, created_by: Optional[uuid.UUID] = None,
) -> tuple[str, OneTimeToken]:
    """Create a new link token. Older unused ones for the same purpose stop working."""
    await revoke_all(db, user_id, purpose)
    token = secrets.token_urlsafe(32)
    now = datetime.now(timezone.utc)
    row = OneTimeToken(
        user_id=user_id, purpose=purpose, token_hash=_hash(token), email=email,
        created_by=created_by, issued_at=now, expires_at=now + TTL[purpose],
    )
    db.add(row)
    await db.flush()
    return token, row


async def find(db: AsyncSession, token: str, purpose: str, lock: bool = False) -> Optional[OneTimeToken]:
    """The stored token, live or not. `lock` holds the row so it can't be used twice at once."""
    query = select(OneTimeToken).where(
        OneTimeToken.token_hash == _hash(token), OneTimeToken.purpose == purpose
    )
    if lock:
        query = query.with_for_update().execution_options(populate_existing=True)
    return (await db.execute(query)).scalar_one_or_none()


def is_live(row: Optional[OneTimeToken]) -> bool:
    return (
        row is not None and row.used_at is None and row.revoked_at is None
        and row.expires_at > datetime.now(timezone.utc)
    )
