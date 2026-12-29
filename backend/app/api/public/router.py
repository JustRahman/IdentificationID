from datetime import date

from fastapi import APIRouter, Depends, Query
from sqlalchemy import select, func
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.deps import get_db
from app.core.exceptions import NotFound
from app.models.company import Company, CompanyStatus
from app.models.product import Product, ProductStatus
from app.models.product_document import ProductDocument
from app.models.product_document_version import ProductDocumentVersion
from app.models.product_image import ProductImage
from app.models.product_translation import ProductTranslation
from app.models.subscription import Subscription
from app.services import search, storage
from app.services.registry_review import is_under_review
from app.services.demo import is_hidden_company, public_company_filter
from app.services.membership import Membership, get_membership, membership_for
from app.services.verification import LEVEL_LABELS, level_for, verified_attributes

router = APIRouter(prefix="/public", tags=["public"])


def _iso(d: date | None) -> str | None:
    return d.isoformat() if d else None


def _safe_signed_url(file_key: str) -> str | None:
    """Best-effort download URL; None if storage is unconfigured or fails."""
    # Seeded/external docs may store a full URL directly - serve it as-is.
    if file_key.startswith("http"):
        return file_key
    if not storage.is_configured():
        return None
    try:
        return storage.get_signed_url(file_key, expires_in=3600)
    except Exception:
        return None


def product_page(
    product: Product, membership: Membership, lang: str = "en", under_review: bool = False
) -> dict:
    """Everything the public product page shows. Also used for the claim-link preview."""
    # Pick requested language, fall back to English
    translation = None
    en_translation = None
    for t in product.translations:
        if t.lang == lang:
            translation = t
        if t.lang == "en":
            en_translation = t
    translation = translation or en_translation

    return {
        "identification_id": product.identification_id,
        "under_review": under_review,
        "name": product.name,
        "category": product.category,
        "brand": product.brand,
        "model": product.model,
        "country_of_origin": product.country_of_origin,
        "published_at": product.published_at.isoformat() if product.published_at else None,
        "company": {
            "manufacturer_id": product.company.manufacturer_id,
            "registry_status": "active" if membership.active else "inactive",
            "last_active": _iso(membership.last_active),
            "verification_level": level_for(
                product.company.trust_score, product.company.trust_checks
            ),
            "verification_label": LEVEL_LABELS[
                level_for(product.company.trust_score, product.company.trust_checks)
            ],
            "display_name": product.company.display_name,
            "country_code": product.company.country_code,
            "website": product.company.website,
            "support_email": product.company.support_email,
            "logo_url": product.company.logo_url,
            "description": product.company.description,
        },
        "translation": {
            "lang": translation.lang,
            "short_description": translation.short_description,
            "full_description": translation.full_description,
            "usage_instructions": translation.usage_instructions,
        } if translation else None,
        "translations": [
            {
                "lang": t.lang,
                "short_description": t.short_description,
                "full_description": t.full_description,
                "usage_instructions": t.usage_instructions,
            }
            for t in product.translations
        ],
        "images": [
            {
                "url": img.url,
                "alt_text": img.alt_text,
                "display_order": img.display_order,
            }
            for img in product.images
        ],
        "documents": [
            {
                "id": str(doc.id),
                "doc_type": doc.doc_type.value,
                "title": doc.title,
                "versions": [
                    {
                        "version": v.version,
                        "file_name": v.file_name,
                        "size_bytes": v.size_bytes,
                        "created_at": v.created_at.isoformat(),
                        "file_url": _safe_signed_url(v.file_key),
                    }
                    for v in sorted(doc.versions, key=lambda v: v.version, reverse=True)
                ],
            }
            for doc in product.documents
        ],
    }


@router.get("/products/{identification_id}")
async def lookup_product(
    identification_id: str,
    lang: str = Query("en"),
    db: AsyncSession = Depends(get_db),
):
    result = await db.execute(
        select(Product)
        .where(
            Product.identification_id == identification_id.upper(),
            Product.status == ProductStatus.published,
        )
        .options(
            selectinload(Product.company),
            selectinload(Product.translations),
            selectinload(Product.documents).selectinload(ProductDocument.versions),
            selectinload(Product.images),
        )
    )
    product = result.scalar_one_or_none()
    if not product or is_hidden_company(product.company):
        raise NotFound("Product not found")

    # Count this view (a scan / public page open).
    product.view_count = (product.view_count or 0) + 1
    await db.commit()

    # Product pages and QR codes keep working after a lapse - they just show
    # the manufacturer's registry status.
    membership = await get_membership(product.company, db)

    under_review = await is_under_review("product", product.identification_id, db) or await is_under_review(
        "manufacturer", product.company.manufacturer_id, db
    )
    return {"success": True, "data": product_page(product, membership, lang, under_review)}


@router.get("/search")
async def search_registry(
    q: str = Query(..., min_length=1),
    page: int = Query(1, ge=1, le=10_000),
    per_page: int = Query(20, ge=1, le=100),
    db: AsyncSession = Depends(get_db),
):
    """Products and companies for a name, brand, model, description, country or ID.

    `data` and `meta` are the products. `companies`, `id_match` (exactly one
    page has this ID) and `suggestions` (only when nothing was found) come on top.
    """
    found = await search.search(q, page, per_page, db)
    return {
        "success": True,
        "data": [
            {
                "identification_id": p.identification_id,
                "name": p.name,
                "category": p.category,
                "brand": p.brand,
                "manufacturer": p.company.display_name,
                "cover_image": p.images[0].url if p.images else None,
            }
            for p in found.products
        ],
        "companies": [
            {
                "display_name": c.display_name,
                "manufacturer_id": c.manufacturer_id,
                "country_code": c.country_code,
                # Hidden after a lapse, like on the manufacturer page.
                "website": c.website if active else None,
                "logo_url": c.logo_url if active else None,
                "product_count": count,
            }
            for c, count, active in found.companies
        ],
        "id_match": found.id_match,
        "suggestions": found.suggestions,
        "meta": {"total": found.total, "page": page, "per_page": per_page},
    }


@router.get("/featured")
async def featured_products(
    limit: int = Query(8, ge=1, le=24),
    db: AsyncSession = Depends(get_db),
):
    """Recently published products for homepage recommendations."""
    result = await db.execute(
        select(Product)
        .join(Product.company)
        .where(Product.status == ProductStatus.published, public_company_filter())
        .options(selectinload(Product.company), selectinload(Product.images))
        .order_by(Product.published_at.desc())
        .limit(limit)
    )
    products = result.scalars().all()
    return {
        "success": True,
        "data": [
            {
                "identification_id": p.identification_id,
                "name": p.name,
                "category": p.category,
                "brand": p.brand,
                "manufacturer": p.company.display_name,
                "cover_image": p.images[0].url if p.images else None,
            }
            for p in products
        ],
    }


@router.get("/companies")
async def list_companies(
    db: AsyncSession = Depends(get_db),
):
    """Registered manufacturers for the search recommendations page."""
    result = await db.execute(
        select(Company, func.count(Product.id).label("product_count"))
        .outerjoin(Product, (Product.company_id == Company.id) & (Product.status == ProductStatus.published))
        .where(Company.status == CompanyStatus.verified, public_company_filter())
        .group_by(Company.id)
        .order_by(func.count(Product.id).desc())
    )
    rows = result.all()
    subs = await db.execute(
        select(Subscription).where(Subscription.company_id.in_([c.id for c, _ in rows]))
    )
    sub_by_company = {sub.company_id: sub for sub in subs.scalars().all()}
    return {
        "success": True,
        "data": [
            {
                "display_name": company.display_name,
                "manufacturer_id": company.manufacturer_id,
                "country_code": company.country_code,
                "website": company.website,
                "product_count": count,
            }
            for company, count in rows
            # Only current registry members are listed.
            if membership_for(company, sub_by_company.get(company.id)).active
        ],
    }


@router.get("/manufacturers/{manufacturer_id}")
async def lookup_manufacturer(
    manufacturer_id: str,
    db: AsyncSession = Depends(get_db),
):
    """Public manufacturer registry profile (MID-XXXX-XXXX) + published products."""
    result = await db.execute(
        select(Company).where(Company.manufacturer_id == manufacturer_id.upper())
    )
    company = result.scalar_one_or_none()
    if is_hidden_company(company):
        company = None
    membership = await get_membership(company, db) if company else None
    # A Manufacturer ID goes public on the first paid activation.
    if not company or not membership.ever_active:
        raise NotFound("Manufacturer not found")

    prod_result = await db.execute(
        select(Product)
        .where(
            Product.company_id == company.id,
            Product.status == ProductStatus.published,
        )
        .options(selectinload(Product.images))
        .order_by(Product.published_at.desc())
    )
    products = prod_result.scalars().all()

    data = manufacturer_profile(company, membership, products)
    data["under_review"] = await is_under_review("manufacturer", company.manufacturer_id, db)
    return {"success": True, "data": data}


def manufacturer_profile(company: Company, membership: Membership, products: list[Product]) -> dict:
    """Public registry profile. Also used for the pre-payment preview."""
    # The Manufacturer ID is permanent, but the full public profile is part of
    # the Registry Membership. After a lapse the page shows a minimal "Inactive"
    # record so existing links and QR codes never break.
    active = membership.active
    level = level_for(company.trust_score, company.trust_checks)
    return {
        "manufacturer_id": company.manufacturer_id,
        "registry_status": "active" if active else "inactive",
        "last_active": _iso(membership.last_active),
        "display_name": company.display_name,
        "legal_name": company.legal_name if active else None,
        "country_code": company.country_code,
        "website": company.website if active else None,
        "support_email": company.support_email if active else None,
        "logo_url": company.logo_url if active else None,
        "description": company.description if active else None,
        "contact_phone": company.contact_phone if active else None,
        "brands": (company.brands or []) if active else [],
        "registered_at": company.created_at.isoformat() if company.created_at else None,
        # Automated signal checks only - not a legal vetting of the company.
        "verification_level": level,
        "verification_label": LEVEL_LABELS[level],
        "verified_attributes": verified_attributes(company.trust_checks),
        "product_count": len(products),
        "products": [] if not active else [
            {
                "identification_id": p.identification_id,
                "name": p.name,
                "category": p.category,
                "brand": p.brand,
                "cover_image": p.images[0].url if p.images else None,
            }
            for p in products
        ],
    }


@router.get("/sitemap")
async def sitemap_entries(db: AsyncSession = Depends(get_db)):
    """IDs of every public product and manufacturer page, for sitemap.xml.

    Same visibility rules as the public pages: published products of non-demo
    companies, and manufacturers whose Manufacturer ID has gone public.
    """
    prod_rows = (await db.execute(
        select(Product.identification_id, Product.updated_at, Product.published_at)
        .join(Company, Company.id == Product.company_id)
        .where(Product.status == ProductStatus.published, public_company_filter())
    )).all()

    companies = (await db.execute(
        select(Company).where(Company.manufacturer_id.is_not(None), public_company_filter())
    )).scalars().all()
    subs = await db.execute(
        select(Subscription).where(Subscription.company_id.in_([c.id for c in companies]))
    )
    sub_by_company = {s.company_id: s for s in subs.scalars().all()}

    def _ts(*values):
        for v in values:
            if v:
                return v.isoformat()
        return None

    return {
        "success": True,
        "data": {
            "products": [
                {"id": iid, "updated": _ts(upd, pub)} for iid, upd, pub in prod_rows if iid
            ],
            "manufacturers": [
                {"id": c.manufacturer_id, "updated": _ts(getattr(c, "updated_at", None), c.created_at)}
                for c in companies
                if membership_for(c, sub_by_company.get(c.id)).ever_active
            ],
        },
    }
