from collections.abc import AsyncGenerator
from uuid import UUID

from fastapi import Depends, Header, Request
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.database import AsyncSessionLocal
from app.core.exceptions import Forbidden, Unauthorized
from app.core.security import decode_token, session_is_current
from app.models.company import Company
from app.models.user import User, UserRole


async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with AsyncSessionLocal() as session:
        try:
            yield session
            await session.commit()
        except Exception:
            await session.rollback()
            raise


async def get_current_user(
    request: Request,
    authorization: str = Header(...),
    db: AsyncSession = Depends(get_db),
) -> User:
    if not authorization.startswith("Bearer "):
        raise Unauthorized("Invalid authorization header")

    token = authorization.removeprefix("Bearer ")
    payload = decode_token(token)
    if not payload or payload.get("type") != "access":
        raise Unauthorized("Invalid or expired token")

    user_id = payload.get("sub")
    if not user_id:
        raise Unauthorized("Invalid token payload")

    result = await db.execute(select(User).where(User.id == UUID(user_id)))
    user = result.scalar_one_or_none()
    if not user or not user.is_active:
        raise Unauthorized("User not found or inactive")
    if not session_is_current(payload, user.password_changed_at):
        raise Unauthorized("Your password was changed. Please log in again.")

    request.state.token_mfa = bool(payload.get("mfa"))
    return user


async def get_current_admin(
    request: Request,
    user: User = Depends(get_current_user),
) -> User:
    if user.role != UserRole.admin:
        raise Forbidden("Admin access required")
    # Once 2-step login is on, admin access needs a session that passed it.
    if user.totp_enabled_at and not getattr(request.state, "token_mfa", False):
        raise Unauthorized("Two-step verification required. Please log in again.")
    return user


async def get_verified_manufacturer(
    user: User = Depends(get_current_user),
) -> User:
    if user.role not in (UserRole.manufacturer, UserRole.admin):
        raise Forbidden("Manufacturer access required")
    return user


async def get_company_editor(
    request: Request,
    x_prepared_company: UUID | None = Header(None),
    user: User = Depends(get_verified_manufacturer),
    db: AsyncSession = Depends(get_db),
) -> User:
    """The user whose company is being edited.

    Normally the signed-in manufacturer. An admin can send X-Prepared-Company to
    build a prepared company with the same routes, only until it is claimed. Used
    only for the company profile, products, photos and documents - never for
    billing, API keys or the agreement.
    """
    if x_prepared_company is None:
        return user
    await get_current_admin(request, user)
    result = await db.execute(
        select(Company).where(Company.id == x_prepared_company).options(selectinload(Company.owner))
    )
    company = result.scalar_one_or_none()
    if company is None or not company.is_unclaimed:
        raise Forbidden("This company can't be edited by an admin. It may already be claimed.")
    request.state.acting_admin_id = user.id
    return company.owner
