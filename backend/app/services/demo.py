"""Demo (made-up) manufacturers seeded for testing.

They are hidden from every public page, search and API unless
SHOW_DEMO_CONTENT=true (local development), so the public registry never
presents invented companies as real manufacturers.

The same two checks also hide prepared companies until they are claimed, so
every public query that uses them is covered.
"""

from sqlalchemy import ColumnElement, and_, or_, true

from app.core.config import settings
from app.models.company import Company

DEMO_COMPANY_NAMES = (
    "ACME Corp", "TechVision", "GreenLeaf", "Nova Tools", "Casa Home", "ZenFit",
)


def public_company_filter() -> ColumnElement[bool]:
    """WHERE clause that hides demo and unclaimed companies (for queries joined to Company)."""
    claimed = or_(Company.prepared_at.is_(None), Company.claimed_at.is_not(None))
    not_demo = true() if settings.show_demo_content else Company.display_name.not_in(DEMO_COMPANY_NAMES)
    return and_(claimed, not_demo)


def is_hidden_company(company: Company | None) -> bool:
    if company is None:
        return False
    is_demo = not settings.show_demo_content and company.display_name in DEMO_COMPANY_NAMES
    return company.is_unclaimed or is_demo
