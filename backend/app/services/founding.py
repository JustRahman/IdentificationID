"""Founding Manufacturers Program: free membership until a fixed date, no card."""

from datetime import date
from typing import Optional

from fastapi import Request
from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.company import Company
from app.models.user import User
from app.services import audit
from app.services.manufacturer_ids import ensure_manufacturer_id


def free_until() -> date:
    return date.fromisoformat(settings.founding_free_until)


async def taken(db: AsyncSession) -> int:
    result = await db.execute(
        select(func.count()).select_from(Company).where(Company.founding_member_since.is_not(None))
    )
    return int(result.scalar() or 0)


async def closed_reason(db: AsyncSession) -> Optional[str]:
    """None while the offer is open."""
    if date.today() >= free_until():
        return "The free registration offer has ended."
    if settings.founding_limit and await taken(db) >= settings.founding_limit:
        return "The free registration offer is full."
    return None


async def activate(company: Company, user: User, request: Request, db: AsyncSession) -> None:
    """Start the free membership and issue the Manufacturer ID. Caller checks eligibility."""
    company.founding_member_since = date.today()
    company.registry_active = True
    company.registry_paid_until = free_until()
    company.registry_cancel_at_period_end = True  # nothing renews automatically
    await ensure_manufacturer_id(company, db)
    await audit.record(db, request, user.id, "billing.registry.founding", "company", company.id,
                       new={"free_until": str(company.registry_paid_until)})
    await db.flush()
