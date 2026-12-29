"""Public search over products and companies.

1. Something that looks like a full ID is looked up directly.
2. Otherwise every word must match somewhere: in the product, its descriptions,
   its company or the company's country. Close spellings count too (pg_trgm),
   except in descriptions.
3. If nothing matches, the closest names are suggested.

Every query here goes through _public_products() or _listed_companies(), so
drafts and hidden or unclaimed companies can't show up, not even as a suggestion.
The search_text columns and search_norm() are created in core/migrations.py.
"""

import re
import unicodedata
from dataclasses import dataclass, field

from sqlalchemy import Text, and_, case, func, literal, literal_column, or_, select, text, union, union_all
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.models.company import Company, CompanyStatus
from app.models.product import Product, ProductStatus
from app.models.product_translation import ProductTranslation
from app.services.countries import COUNTRY_CODES
from app.services.demo import public_company_filter
from app.services.membership import active_membership_filter, get_membership

MAX_QUERY = 200
MAX_WORDS = 8
MAX_COMPANIES = 30
MAX_SUGGESTIONS = 3
# Close spellings, 0 to 1. The loose value is only used when the strict one finds nothing.
STRICT, LOOSE, SUGGEST, ID_SUGGEST = 0.65, 0.4, 0.4, 0.5
SHORT_WORD, SHORT_WORD_MIN = 7, 0.5  # a short word has to be closer than LOOSE
SMALL_WORDS = {"a", "an", "and", "by", "for", "from", "in", "of", "on", "or", "the", "to", "with"}

PRODUCT_TEXT = literal_column("products.search_text", Text)
COMPANY_TEXT = literal_column("companies.search_text", Text)
DESCRIPTION = literal_column("product_translations.search_text", Text)


@dataclass
class Found:
    products: list[Product] = field(default_factory=list)
    total: int = 0
    companies: list[tuple[Company, int, bool]] = field(default_factory=list)  # company, products, active member
    id_match: dict | None = None
    suggestions: list[str] = field(default_factory=list)


def _public_products(*columns):
    return select(*columns).join(Company, Company.id == Product.company_id).where(
        Product.status == ProductStatus.published, public_company_filter()
    )


def _listed_companies(*columns):
    """Same companies as the public manufacturer list."""
    return select(*columns).select_from(Company).where(
        Company.status == CompanyStatus.verified, public_company_filter(), active_membership_filter()
    )


# --- IDs ---

def _read_id(q: str) -> tuple[str | None, str] | None:
    """("IID" / "MID" / None, 8 characters) if the query has the shape of a full ID."""
    plain = re.sub(r"[\W_]+", "", q).upper()
    m = re.fullmatch(r"([I1L][I1L]D|M[I1L]D)?([A-Z0-9]{8})", plain)
    if not m:
        return None
    prefix = m[1] and ("MID" if m[1][0] == "M" else "IID")
    return prefix, m[2]


def _spellings(prefix: str, body: str) -> set[str]:
    """IDs are made without 0, 1, I and O, so a typed 1 or I is an L. The other
    spellings only matter for old test IDs."""
    bodies = {body, re.sub("[1I]", "L", body), body.replace("O", "0").replace("I", "1")}
    return {f"{prefix}-{b[:4]}-{b[4:]}" for b in bodies}


async def _by_id(prefix: str | None, body: str, db: AsyncSession) -> Found:
    found = Found()
    if prefix != "MID":
        rows = await db.execute(
            _public_products(Product)
            .where(Product.identification_id.in_(_spellings("IID", body)))
            .options(selectinload(Product.company), selectinload(Product.images))
        )
        found.products = list(rows.scalars())
        found.total = len(found.products)
    if prefix != "IID":
        rows = await db.execute(select(Company, _product_count()).where(
            Company.manufacturer_id.in_(_spellings("MID", body)), public_company_filter()
        ))
        # Same rule as the manufacturer page: it stays up after a membership lapses.
        for company, count in rows.all():
            membership = await get_membership(company, db)
            if membership.ever_active:
                found.companies.append((company, count, membership.active))
    if len(found.products) + len(found.companies) == 1:
        found.id_match = (
            {"type": "product", "id": found.products[0].identification_id} if found.products
            else {"type": "company", "id": found.companies[0][0].manufacturer_id}
        )
    return found


def _mistyped_id(q: str) -> tuple[str, str, str] | None:
    """(prefix, 4 characters, 4 characters) for text that can only be meant as an ID.
    Not "midi dress 42" or "midsummer24", which also have 11 characters."""
    m = re.fullmatch(r"(IID[\W_]*|MID[\W_]+)([A-Z0-9]{4})[\W_]*([A-Z0-9]{4})", q.upper())
    return (m[1][:3], m[2].lower(), m[3].lower()) if m and re.search(r"\d", m[2] + m[3]) else None


# --- Words ---

def _starts_word(word: str) -> str:
    # Chinese and similar text has no spaces, so there a word can start anywhere.
    return f"% {word}%" if word.isascii() else f"%{word}%"


def _can_be_misspelled(word: str) -> bool:
    # Not model numbers or parts of IDs ("A100" is not a typo of "A101"), and not
    # very short words ("golf" is not a typo of "gold").
    return len(word) >= 5 and not re.search(r"\d", word)


def _matches(doc, word: str):
    """The word is in this text: as typed, without its spaces, or spelled a bit differently."""
    if len(word) < 3 and word.isascii():
        return doc.like(f"% {word}%")
    options = [doc.like(f"%{word}%")]
    if len(word) >= 4 and " " not in word:
        # "testgadget" finds "test gadget". It has to start where a word starts, so "arts"
        # doesn't find "smart sofa", except in IDs ("FV7SAEV" is part of "GFV7 SAEV").
        start = "" if re.search(r"\d", word) else r"\m"
        options.append(doc.op("~")(start + " ?".join(word)))
    # "fone" and "phone" sound the same but share few letters.
    for other in {word.replace("f", "ph"), word.replace("ph", "f")} - {word}:
        options.append(doc.like(f"% {other}%"))
    if _can_be_misspelled(word):
        similar = literal(word, Text)
        close = similar.op("<%")(doc)
        if len(word) < SHORT_WORD:
            close = and_(close, func.word_similarity(similar, doc) >= SHORT_WORD_MIN)
        options.append(close)
    return or_(*options)


def _company_matches(doc, word: str):
    code = COUNTRY_CODES.get(word)
    return or_(_matches(doc, word), Company.country_code == code) if code else _matches(doc, word)


def _shown_company_text():
    """Legal name and brands are hidden once a membership lapses, so they must not be findable."""
    shown = func.search_norm(Company.display_name + " " + func.coalesce(Company.manufacturer_id, ""))
    return case((active_membership_filter(), COMPANY_TEXT), else_=shown)


def _products_with(word: str):
    """IDs of products where the word matches somewhere. One index lookup per table."""
    companies = select(Company.id).where(
        _company_matches(COMPANY_TEXT, word),  # uses the index
        _company_matches(_shown_company_text(), word),
    )
    places = [
        select(Product.id).where(_matches(PRODUCT_TEXT, word)),
        # Long texts: no close spellings here, that is slow and finds too much.
        select(ProductTranslation.product_id).where(DESCRIPTION.like(_starts_word(word))),
        select(Product.id).where(Product.company_id.in_(companies)),
    ]
    if word == "other":
        # This category is left out of search_text, or "mother" would find all of it.
        places.append(select(Product.id).where(Product.category == word))
    return union(*places)


def _score(name, whole: str, words: list[str], *docs):
    """Exact name, then name that starts with the query, then where and how well each word matches."""
    joined = func.replace(func.search_norm(name), " ", "")
    score = case((joined == whole, 4.0), (joined.like(f"{whole}%"), 2.0), else_=0.0)
    for word in words:
        places = [(func.search_norm(name).like(_starts_word(word)), 1.0)]
        places += [(doc.like(_starts_word(word)), 0.8 - 0.2 * i) for i, doc in enumerate(docs)]
        score += case(*places, else_=0.0) + func.word_similarity(literal(word, Text), docs[0]) * 0.5
    return score


def _product_count():
    return (
        select(func.count(Product.id))
        .where(Product.company_id == Company.id, Product.status == ProductStatus.published)
        .correlate(Company).scalar_subquery()
    )


async def _set_threshold(value: float, db: AsyncSession) -> None:
    """How close a spelling must be for the <% operator. Only for this transaction."""
    await db.execute(select(func.set_config("pg_trgm.word_similarity_threshold", str(value), True)))


async def _split(q: str, db: AsyncSession) -> tuple[str, list[str]]:
    """(the whole query without spaces, the words to look for)"""
    normalized = (await db.execute(select(func.search_norm(q)))).scalar() + " "
    whole = normalized.replace(" ", "")
    words = []
    # Keep country names of several words together ("south korea").
    for name in sorted(COUNTRY_CODES, key=len, reverse=True):
        if " " in name and f" {name} " in normalized:
            normalized = normalized.replace(f" {name} ", " ")
            words.append(name)
    words += normalized.split()
    words = list(dict.fromkeys(words))
    return whole, [w for w in words if w not in SMALL_WORDS][:MAX_WORDS] or words[:MAX_WORDS]


async def _load(query, order, page: int, per_page: int, db: AsyncSession) -> tuple[list[Product], int]:
    total = (await db.execute(select(func.count()).select_from(query.subquery()))).scalar() or 0
    rows = await db.execute(
        query.options(selectinload(Product.company), selectinload(Product.images))
        .order_by(*order, Product.published_at.desc().nulls_last(), Product.id)
        .offset((page - 1) * per_page)
        .limit(per_page)
    )
    return list(rows.scalars()), total


async def _by_words(whole: str, words: list[str], page: int, per_page: int, db: AsyncSession) -> Found:
    products, total = await _load(
        _public_products(Product).where(*(Product.id.in_(_products_with(w)) for w in words)),
        [_score(Product.name, whole, words, PRODUCT_TEXT, _shown_company_text()).desc()],
        page, per_page, db,
    )
    companies = await db.execute(
        _listed_companies(Company, _product_count())
        .where(*(_company_matches(COMPANY_TEXT, w) for w in words))
        .order_by(_score(Company.display_name, whole, words, COMPANY_TEXT).desc(), Company.display_name)
        .limit(MAX_COMPANIES)
    )
    return Found(products=products, total=total, companies=[(c, n, True) for c, n in companies])


async def _closest(words: list[str], sources: list, minimum: float, db: AsyncSession) -> list[str]:
    """The visible names (or IDs) most like the query. sources: (select function, label, search text)."""
    words = [w for w in words if len(w) >= 3]
    if not words:
        return []
    await _set_threshold(SUGGEST, db)
    query = "".join(words)
    parts = []
    for select_from, label, doc in sources:
        norm = func.search_norm(label)
        each = sum(func.word_similarity(literal(w, Text), norm) for w in words) / len(words)
        whole = func.similarity(literal(query, Text), func.replace(norm, " ", ""))
        close = or_(*(literal(w, Text).op("<%")(doc) for w in {*words, query}))
        parts.append(select_from(func.btrim(label).label("label"), func.greatest(each, whole).label("score"))
                     .where(label.is_not(None), close))
    names = union_all(*parts).subquery()
    best = func.max(names.c.score)
    rows = await db.execute(
        select(names.c.label).group_by(names.c.label).having(best >= minimum)
        .order_by(best.desc(), names.c.label).limit(MAX_SUGGESTIONS)
    )
    return list(rows.scalars())


async def _plain(q: str, page: int, per_page: int, db: AsyncSession) -> Found:
    """Used only if the database has no pg_trgm / unaccent: the text as typed, nothing fuzzy."""
    def has(column):
        return column.icontains(q, autoescape=True)

    products, total = await _load(
        _public_products(Product).where(
            or_(*(has(c) for c in (Product.name, Product.brand, Product.model, Product.category, Company.display_name)))
        ), [], page, per_page, db,
    )
    companies = await db.execute(
        _listed_companies(Company, _product_count()).where(has(Company.display_name))
        .order_by(Company.display_name).limit(MAX_COMPANIES)
    )
    return Found(products=products, total=total, companies=[(c, n, True) for c, n in companies])


async def search(q: str, page: int, per_page: int, db: AsyncSession) -> Found:
    q = unicodedata.normalize("NFKC", q.replace("\x00", "")).strip()[:MAX_QUERY]
    if not q:
        return Found()

    looks_like_id = _read_id(q)
    if looks_like_id:
        found = await _by_id(*looks_like_id, db)
        if found.products or found.companies:
            return found

    if not (await db.execute(text("SELECT to_regproc('search_norm') IS NOT NULL"))).scalar():
        return await _plain(q, page, per_page, db)

    # A mistyped ID must not open somebody else's product: only suggest IDs.
    mistyped = _mistyped_id(q)
    if mistyped:
        prefix, *halves = mistyped
        sources = {
            "IID": (_public_products, Product.identification_id, PRODUCT_TEXT),
            "MID": (_listed_companies, Company.manufacturer_id, COMPANY_TEXT),
        }
        return Found(suggestions=await _closest(halves, [sources[prefix]], ID_SUGGEST, db))

    whole, words = await _split(q, db)
    if not words:
        return Found()
    for threshold in (STRICT, LOOSE):
        await _set_threshold(threshold, db)
        found = await _by_words(whole, words, page, per_page, db)
        if found.total or found.companies:
            return found
    found.suggestions = await _closest(words, [
        (_public_products, Product.name, PRODUCT_TEXT),
        (_public_products, Product.brand, PRODUCT_TEXT),
        (_listed_companies, Company.display_name, COMPANY_TEXT),
    ], SUGGEST, db)
    return found
