"""Prepared pages: we build a manufacturer's pages, they claim them with a private link.

Admin side: create the hidden company, get a claim link, preview. The pages are
filled in with the normal manufacturer routes (see get_company_editor).
Public side: /claim/{token} shows the preview and turns the placeholder user
into the manufacturer's real login.
"""

import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, BackgroundTasks, Depends, Header, Request
from pydantic import BaseModel, EmailStr, Field, field_validator
from sqlalchemy import func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.api.agreement.router import AcceptRequest, require_current_text
from app.api.auth.schemas import TokenResponse, min_password_length
from app.api.companies.router import run_checks_after_claim
from app.api.companies.schemas import _clean_website
from app.api.public.router import manufacturer_profile, product_page
from app.core.config import settings
from app.core.deps import get_current_admin, get_db
from app.core.exceptions import AppException, Conflict, NotFound, RateLimited
from app.core.security import (
    create_access_token, decode_token, hash_password, session_tokens,
)
from app.models.company import Company, CompanyStatus
from app.models.one_time_token import OneTimeToken
from app.models.product import Product, ProductStatus
from app.models.product_document import ProductDocument
from app.models.user import User, UserRole
from app.services import agreement, audit, founding, indexnow, one_time_tokens
from app.services.email import send_verification_email
from app.services.membership import Membership
from app.services.rate_limit import allow

admin_router = APIRouter(prefix="/admin/prepared", tags=["admin"])
claim_router = APIRouter(prefix="/claim", tags=["claim"])

CONTACT = "hello@identificationid.com"
# Shown as it will look once claimed and active.
PREVIEW_MEMBERSHIP = Membership(active=True, included_in_plan=False, paid_until=None, last_active=None)


class PrepareRequest(BaseModel):
    company_name: str = Field(min_length=2, max_length=255)
    country_code: str = Field(pattern="^[A-Za-z]{2}$")
    website: str | None = Field(default=None, max_length=500)
    contact_email: EmailStr

    @field_validator("website")
    @classmethod
    def _website(cls, v: str | None) -> str | None:
        return _clean_website(v)


class ClaimLink(BaseModel):
    # In the body, not the address: addresses end up in server logs.
    token: str = Field(max_length=200)


class ClaimRequest(ClaimLink):
    email: EmailStr
    password: str
    # Ticked by the claimant on the page, never by us.
    agreement: AcceptRequest

    _password = field_validator("password")(min_password_length)


async def _email_taken(email: str, db: AsyncSession) -> bool:
    result = await db.execute(select(User.id).where(func.lower(User.email) == email.lower()).limit(1))
    return result.first() is not None


async def _preview(company: Company, db: AsyncSession) -> dict:
    """The company page and every published product page, exactly as they will look live."""
    products = (await db.execute(
        select(Product)
        .where(Product.company_id == company.id, Product.status == ProductStatus.published)
        .options(
            selectinload(Product.company), selectinload(Product.translations),
            selectinload(Product.documents).selectinload(ProductDocument.versions),
            selectinload(Product.images),
        )
        .order_by(Product.published_at.desc())
    )).scalars().all()
    return {
        "company": manufacturer_profile(company, PREVIEW_MEMBERSHIP, products),
        "products": [product_page(p, PREVIEW_MEMBERSHIP) for p in products],
    }


# --- Admin ---

async def _unclaimed_company(company_id: uuid.UUID, db: AsyncSession) -> Company:
    company = await db.get(Company, company_id, with_for_update=True, populate_existing=True)
    if company is None or company.prepared_at is None:
        raise NotFound("Prepared company not found")
    if not company.is_unclaimed:
        raise Conflict("This company has already been claimed.")
    return company


@admin_router.get("")
async def list_prepared(
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    companies = (await db.execute(
        select(Company).where(Company.prepared_at.is_not(None)).order_by(Company.prepared_at.desc())
    )).scalars().all()
    owner_ids = [c.owner_user_id for c in companies]
    links = (await db.execute(
        select(OneTimeToken)
        .where(OneTimeToken.user_id.in_(owner_ids), OneTimeToken.purpose == one_time_tokens.CLAIM)
        .order_by(OneTimeToken.issued_at)
    )).scalars().all()
    latest = {t.user_id: t for t in links}
    counts = {row.company_id: row for row in (await db.execute(
        select(
            Product.company_id,
            func.count(Product.id).label("total"),
            func.count(Product.id).filter(Product.status == ProductStatus.published).label("published"),
        ).where(Product.company_id.in_([c.id for c in companies])).group_by(Product.company_id)
    )).all()}

    def row(c: Company) -> dict:
        link = latest.get(c.owner_user_id)
        if c.claimed_at:
            status = "claimed"
        elif link is None:
            status = "prepared"
        else:
            status = "opened" if link.opened_at else "link_sent"
        count = counts.get(c.id)
        return {
            "id": str(c.id),
            "display_name": c.display_name,
            "country_code": c.country_code,
            "website": c.website,
            "contact_email": c.claim_email,
            "manufacturer_id": c.manufacturer_id,
            "status": status,
            "products": count.total if count else 0,
            "published_products": count.published if count else 0,
            "prepared_at": c.prepared_at.isoformat(),
            "link_created_at": link.issued_at.isoformat() if link else None,
            "link_expires_at": link.expires_at.isoformat() if link else None,
            "opened_at": link.opened_at.isoformat() if link and link.opened_at else None,
            "claimed_at": c.claimed_at.isoformat() if c.claimed_at else None,
        }

    return {"success": True, "data": [row(c) for c in companies]}


@admin_router.post("")
async def prepare_company(
    body: PrepareRequest,
    request: Request,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """Create a hidden company owned by a placeholder user that can never log in."""
    if await _email_taken(body.contact_email, db):
        raise Conflict("This email already has an account, so its owner can add the company themselves.")
    now = datetime.now(timezone.utc)
    # The contact email stays on the company: on the user it would block that
    # person from signing up normally.
    owner = User(
        email=f"prepared-{uuid.uuid4().hex}@prepared.invalid",
        password_hash=None, role=UserRole.manufacturer, is_active=False,
    )
    db.add(owner)
    await db.flush()
    name = body.company_name.strip()
    company = Company(
        owner_user_id=owner.id, legal_name=name, display_name=name,
        country_code=body.country_code.upper(), website=body.website,
        support_email=body.contact_email, claim_email=body.contact_email,
        prepared_at=now, status=CompanyStatus.verified, verified_at=now,
    )
    db.add(company)
    await db.flush()
    await audit.record(db, request, admin.id, "admin.prepared.create", "company", company.id, new={
        "display_name": name, "country_code": company.country_code,
        "website": company.website, "contact_email": company.claim_email,
    })
    return {"success": True, "data": {"id": str(company.id), "display_name": name}}


@admin_router.post("/{company_id}/claim-link")
async def create_claim_link(
    company_id: uuid.UUID,
    request: Request,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    """New 30-day link; any earlier link stops working. The full link is shown only once."""
    company = await _unclaimed_company(company_id, db)
    token, row = await one_time_tokens.issue(
        db, company.owner_user_id, one_time_tokens.CLAIM, email=company.claim_email, created_by=admin.id
    )
    await audit.record(db, request, admin.id, "admin.prepared.claim_link", "company", company.id,
                       new={"expires_at": row.expires_at.isoformat()})
    return {"success": True, "data": {
        "url": f"{settings.frontend_url.rstrip('/')}/claim/{token}",
        "expires_at": row.expires_at.isoformat(),
    }}


@admin_router.get("/{company_id}/preview")
async def preview_prepared(
    company_id: uuid.UUID,
    admin: User = Depends(get_current_admin),
    db: AsyncSession = Depends(get_db),
):
    company = await db.get(Company, company_id)
    if company is None or company.prepared_at is None:
        raise NotFound("Prepared company not found")
    return {"success": True, "data": await _preview(company, db)}


# --- Public claim link ---

def _link_error(row: OneTimeToken | None) -> AppException:
    if row is not None and row.used_at is not None:
        message = "This link has already been used. If you created your login with it, please log in."
    elif row is not None:
        message = "This link has expired or was replaced by a newer one."
    else:
        message = "This link is not valid. Please check that you opened the full link."
    return AppException("CLAIM_LINK_INVALID", f"{message} Need help? Write to {CONTACT}.", 410)


async def _is_admin(authorization: str | None, db: AsyncSession) -> bool:
    payload = decode_token((authorization or "").removeprefix("Bearer "))
    if not payload or payload.get("type") != "access":
        return False
    user = await db.get(User, uuid.UUID(payload["sub"]))
    return user is not None and user.role == UserRole.admin


@claim_router.post("/view")
async def view_claim(
    body: ClaimLink,
    request: Request,
    authorization: str | None = Header(None),
    db: AsyncSession = Depends(get_db),
):
    if not allow(f"claim-view:{audit.client_ip(request)}", 60, 15 * 60):
        raise RateLimited()
    row = await one_time_tokens.find(db, body.token, one_time_tokens.CLAIM)
    if not one_time_tokens.is_live(row):
        raise _link_error(row)
    company = (await db.execute(
        select(Company).where(Company.owner_user_id == row.user_id)
    )).scalar_one_or_none()
    if company is None or not company.is_unclaimed:
        raise _link_error(row)
    if row.opened_at is None and not await _is_admin(authorization, db):
        row.opened_at = datetime.now(timezone.utc)
    return {"success": True, "data": {
        **await _preview(company, db),
        "email": row.email,
        # The name in the agreement sentence, as recorded on acceptance.
        "agreement_company_name": company.legal_name or company.display_name,
        "free_until": None if await founding.closed_reason(db) else founding.free_until().isoformat(),
    }}


@claim_router.post("", response_model=TokenResponse)
async def claim_company(
    body: ClaimRequest,
    request: Request,
    background: BackgroundTasks,
    db: AsyncSession = Depends(get_db),
):
    if not allow(f"claim:{audit.client_ip(request)}", 10, 15 * 60):
        raise RateLimited()
    row = await one_time_tokens.find(db, body.token, one_time_tokens.CLAIM)
    if row is None:
        raise _link_error(None)
    # Lock the company, then the link (same order as creating a link), so two
    # submits at once can't both succeed.
    company = (await db.execute(
        select(Company).where(Company.owner_user_id == row.user_id)
        .with_for_update().execution_options(populate_existing=True)
    )).scalar_one_or_none()
    row = await one_time_tokens.find(db, body.token, one_time_tokens.CLAIM, lock=True)
    if not one_time_tokens.is_live(row) or company is None or not company.is_unclaimed:
        raise _link_error(row)
    require_current_text(body.agreement)
    taken = Conflict(
        "This email already has an account. Please use a different email, "
        f"or write to {CONTACT} and we will connect the page to your account."
    )
    if await _email_taken(body.email, db):
        raise taken

    now = datetime.now(timezone.utc)
    user = await db.get(User, row.user_id)
    email_confirmed = body.email.lower() == (row.email or "").lower()
    user.email = body.email
    user.password_hash = hash_password(body.password)
    user.is_active = True
    # They opened a link we sent to this address, so it is theirs.
    user.email_verified_at = now if email_confirmed else None
    company.claimed_at = now
    row.used_at = now
    try:
        await db.flush()
    except IntegrityError:  # the same email signed up a moment ago
        raise taken

    await audit.record(db, request, user.id, "company.claim", "company", company.id,
                       new={"claimed_at": now.isoformat(), "email_confirmed": email_confirmed})
    await agreement.accept(
        user_id=user.id, user_email=user.email, company_id=company.id,
        company_name=company.legal_name or company.display_name, manufacturer_id=None,
        authorized_person_name=body.agreement.authorized_person_name.strip(), billing_period=None,
        ip_address=audit.client_ip(request), user_agent=request.headers.get("user-agent"), db=db,
    )
    # Same free membership as a normal sign-up. If the offer has ended, the
    # dashboard takes them to the usual activation step instead.
    if await founding.closed_reason(db) is None:
        await founding.activate(company, user, request, db)

    products = (await db.execute(
        select(Product).where(Product.company_id == company.id, Product.status == ProductStatus.published)
    )).scalars().all()
    for product in products:
        product.published_at = now  # the day the page really became public
        indexnow.notify_product(product.identification_id, company.manufacturer_id)
    await db.flush()

    if not email_confirmed:
        verify_token = create_access_token(str(user.id), token_type="email_verify", ttl_hours=24)
        background.add_task(send_verification_email, user.email, verify_token)
    background.add_task(run_checks_after_claim, company.id)
    return TokenResponse(**session_tokens(user))
