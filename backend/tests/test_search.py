"""Public search: loose IDs, typos, word order, missing spaces, ranking, hidden pages."""

import uuid
from datetime import date, datetime, timedelta, timezone

import pytest
from sqlalchemy import text, update

from app.core import migrations
from app.models import Company, Product, ProductStatus, ProductTranslation, User, UserRole
from app.models.company import CompanyStatus
from tests.db import requires_db, run
from tests.test_legal import _clear_overrides, client_for  # noqa: F401 (fixture)

pytestmark = requires_db

NOW = datetime.now(timezone.utc)

HUB, HOLDER, ADAPTER = "IID-T2QX-HUBS", "IID-T3QX-HLDR", "IID-T4QX-ADPT"
OPAL, LABRADORITE, MOONSTONE = "IID-T5QX-WPAL", "IID-T6QX-LABR", "IID-TL47-SMPL"
SCARF, HIDDEN, DRAFT = "IID-T7QX-SCRF", "IID-T8QX-TWLS", "IID-T9QX-DRFT"
GADGET, NORA, TEXTILE, TOWELS = "MID-T2GX-TEST", "MID-TL49-LFWE", "MID-T4GX-TEST", "MID-T5GX-TEST"


async def add_company(db, name, mid, country, **extra):
    user = User(email=f"s-{uuid.uuid4().hex[:8]}@test.dev", role=UserRole.manufacturer, is_active=True)
    db.add(user)
    await db.flush()
    values = {
        "legal_name": f"{name} Legal", "registry_active": True, "registry_paid_until": date(2099, 1, 1),
        "status": CompanyStatus.verified, **extra,
    }
    company = Company(owner_user_id=user.id, display_name=name, manufacturer_id=mid, country_code=country, **values)
    db.add(company)
    await db.flush()
    return company


async def add_product(db, company, iid, name, brand=None, category="other", age=1, description=None, **extra):
    values = {"status": ProductStatus.published, "published_at": NOW - timedelta(days=age), **extra}
    product = Product(company_id=company.id, identification_id=iid, name=name, brand=brand, category=category, **values)
    db.add(product)
    await db.flush()
    if description:
        db.add(ProductTranslation(product_id=product.id, lang="en", short_description=description))
        await db.flush()
    return product


async def fill(db):
    """A small made-up registry. Rows left behind by other tests are switched off."""
    await db.execute(update(Product).values(status=ProductStatus.draft))
    await db.execute(update(Company).values(status=CompanyStatus.rejected))
    gadget = await add_company(db, "TEST GADGET", GADGET, "AE")
    await add_product(db, gadget, HOLDER, "Air Vent Magnetic Car Phone Holder", "TEST GADGET", model="HX-200")
    await add_product(db, gadget, ADAPTER, "4K USB-C to HDMI Display Adapter", "TEST GADGET", "electronics")
    await add_product(db, gadget, HUB, "Smart Multiport USB-C Hub Pro", "TEST GADGET (FZE)", "electronics")

    nora = await add_company(db, "Nora Sampleton", NORA, "CA", brands=["Examplify"])
    await add_product(db, nora, OPAL, "Gold filled opal earrings ", "Examplify",
                      description="A gift box is included. Hypoallergenic.")
    await add_product(db, nora, LABRADORITE, "Labradorite Earrings ", "Examplify")
    await add_product(db, nora, MOONSTONE, "Gold Filled Earrings with Moonstone ", "Examplify")

    textile = await add_company(db, "Örnek Bıyık Şti", TEXTILE, "TR", legal_name="Deneme Kumaş Sanayi")
    await add_product(db, textile, SCARF, "Шёлковый платок 丝绸围巾", "Örnek", "clothing")

    # Prepared for a manufacturer and not claimed yet, but otherwise complete.
    towels = await add_company(db, "Test Towels Ltd", TOWELS, "TR", brands=["Hiddenbrand"], prepared_at=NOW)
    await add_product(db, towels, HIDDEN, "Turkish Cotton Bath Towels", "Hiddenbrand",
                      description="Wonderfully absorbent")
    await add_product(db, gadget, DRAFT, "Unfinished Lampshade", "TEST GADGET", status=ProductStatus.draft)
    return towels


def search(queries, setup=None):
    """Answers for each query, on the made-up registry."""
    out = {}

    async def scenario(db):
        towels = await fill(db)
        if setup:
            await setup(db, towels)
        async with client_for(db) as c:
            for q in queries:
                r = await c.get("/public/search", params={"q": q})
                assert r.status_code == 200, (q, r.text)
                out[q] = r.json()

    run(scenario)
    return out


def iids(body):
    return [p["identification_id"] for p in body["data"]]


def mids(body):
    return [c["manufacturer_id"] for c in body["companies"]]


TEXT_QUERIES = {
    # already worked before
    "moonstone": [MOONSTONE],
    "earrings": [OPAL, LABRADORITE, MOONSTONE],
    "opal": [OPAL],
    "labradorite": [LABRADORITE],
    "gold filled": [OPAL, MOONSTONE],
    "Nora": [OPAL, LABRADORITE, MOONSTONE],
    "Examplify": [OPAL, LABRADORITE, MOONSTONE],
    "TEST GADGET": [HUB, HOLDER, ADAPTER],
    "phone holder": [HOLDER],
    # typos
    "earings": [OPAL, LABRADORITE, MOONSTONE],
    "moonstne": [MOONSTONE],
    "examplfy": [OPAL, LABRADORITE, MOONSTONE],
    "fone holder": [HOLDER],
    # words apart, any order
    "Moonstone earrings": [MOONSTONE],
    "test smart hub": [HUB],
    "usb c hub": [HUB],
    "holder for the phone": [HOLDER],
    # spaces
    "testgadget": [HUB, HOLDER, ADAPTER],
    "usbc hub": [HUB],
    "moon stone": [MOONSTONE],
    # other fields
    "hx200": [HOLDER],
    "electronics": [HUB, ADAPTER],
    "other": [OPAL, LABRADORITE, MOONSTONE, HOLDER],
    "hypoallergenic": [OPAL],
    "canada opal": [OPAL],
    # accents and other languages
    "biyik sti": [SCARF],
    "BIYIK ŞTİ": [SCARF],
    "ornek": [SCARF],
    "deneme kumas": [SCARF],
    "ПЛАТОК": [SCARF],
    "шелковый": [SCARF],
    "围巾": [SCARF],
    # not close enough
    "mother": [],
    "golf": [],
    "HX-201": [],
    "smarts": [HUB],
    "arts": [],
}


def test_text_queries():
    answers = search(TEXT_QUERIES)
    got = {q: sorted(iids(a)) for q, a in answers.items()}
    assert got == {q: sorted(want) for q, want in TEXT_QUERIES.items()}
    assert all(a["meta"]["total"] == len(a["data"]) for a in answers.values())


def test_companies_are_returned_too():
    want = {
        "TEST GADGET": [GADGET], "testgadget": [GADGET], "test gadgte": [GADGET], "Nora": [NORA],
        "examplify": [NORA], "sampelton": [NORA], "united arab emirates": [GADGET], "canada": [NORA],
        "Deneme Kumaş": [TEXTILE], "TL49": [NORA], "labradorite": [],
    }
    answers = search(want)
    assert {q: mids(a) for q, a in answers.items()} == want
    assert answers["Nora"]["companies"][0] == {
        "display_name": "Nora Sampleton", "manufacturer_id": NORA, "country_code": "CA",
        "website": None, "logo_url": None, "product_count": 3,
    }


@pytest.mark.parametrize("prefix,body,found", [("IID", "TL47SMPL", MOONSTONE), ("MID", "TL49LFWE", NORA)])
def test_loose_ids(prefix, body, found):
    a, b = body[:4], body[4:]
    queries = [
        f"{prefix}-{a}-{b}", f"{prefix} {a} {b}", f"{prefix}{a}{b}", f"{prefix}_{a}_{b}".lower(),
        f"{prefix}.{a}.{b}", f"{prefix}-{a}-{b}".lower(), f"  {prefix} {a}  {b}  ", f"{prefix}\u2013{a}\u2013{b}",
        f"{a}{b}", f"{a}-{b}", f"{a} {b}",
        # 1 and I are never used in IDs, so they can only be an L.
        f"{prefix}-{a.replace('L', '1')}-{b}", f"{prefix}-{a.replace('L', 'I')}-{b}",
        f"{a.replace('L', '1')}{b.replace('L', 'i')}", f"{prefix.replace('I', '1')}-{a}-{b}",
    ]
    for q, answer in search(queries).items():
        assert answer["id_match"] == {"type": "product" if prefix == "IID" else "company", "id": found}, q
        assert iids(answer) + mids(answer) == [found], q


def test_letter_o_and_zero():
    async def old_id(db, towels):
        gadget = await add_company(db, "Old Example", "MID-T0G0-TEST", "AE")
        await add_product(db, gadget, "IID-T0Q1-TEST", "Old thing")

    for q, answer in search(["IID TOQ1 TEST", "toqitest"], old_id).items():
        assert answer["id_match"] == {"type": "product", "id": "IID-T0Q1-TEST"}, q


def test_partial_ids_show_results():
    answers = search(["TL47", "L47-SMPL", "L47SMPL", "IID TL47", "iidtl47", "SMPL", "T6QX LAB"])
    assert {q: iids(a) for q, a in answers.items()} == {
        **{q: [MOONSTONE] for q in answers}, "T6QX LAB": [LABRADORITE],
    }
    assert all(a["id_match"] is None for a in answers.values())


def test_wrong_id_suggests_instead_of_showing_another_product():
    answer = search(["IID-TL47-SMPX"])["IID-TL47-SMPX"]
    assert answer["data"] == [] and answer["companies"] == [] and answer["id_match"] is None
    assert answer["suggestions"] == [MOONSTONE]


def test_normal_text_is_not_mistaken_for_an_id():
    async def add(db, towels):
        us = await add_company(db, "Dress Example", "MID-T8GX-TEST", "US")
        for iid, name in [("IID-M2QX-NAME", "Midi dress 42"), ("IID-M3QX-NAME", "Midsummer 24 candle"),
                          ("IID-M4QX-NAME", "Lid for pot 24"), ("IID-M5QX-NAME", "Midsummer24 lamp")]:
            await add_product(db, us, iid, name)

    answers = search(["midi dress 42", "midsummer 24", "lid for pot 24", "midsummer24", "united states of america"], add)
    assert iids(answers["midi dress 42"]) == ["IID-M2QX-NAME"]
    assert iids(answers["midsummer 24"]) == ["IID-M3QX-NAME"]
    assert iids(answers["lid for pot 24"]) == ["IID-M4QX-NAME"]
    assert sorted(iids(answers["midsummer24"])) == ["IID-M3QX-NAME", "IID-M5QX-NAME"]
    assert mids(answers["united states of america"]) == ["MID-T8GX-TEST"]


def test_did_you_mean():
    answers = search(["labradoodle ringz", "gadgt tset", "zzzzqqqq", "---", "   ", "%", "\x00", "a" * 5000])
    assert "TEST GADGET" in answers["gadgt tset"]["suggestions"]
    assert "Labradorite Earrings" in answers["labradoodle ringz"]["suggestions"]
    assert answers["labradoodle ringz"]["data"] == []
    assert answers["zzzzqqqq"]["suggestions"] == []
    assert all(len(a["suggestions"]) <= 3 for a in answers.values())
    # Only offered when nothing was found.
    assert search(["opal"])["opal"]["suggestions"] == []


HIDDEN_QUERIES = [
    "towels", "towel", "towls", "Turkish Cotton Bath Towels", "cotton", "turkish coton", "bathtowels",
    HIDDEN, HIDDEN.replace("-", ""), HIDDEN[4:], "T8QX", "T8QX TWLZ", "IID-T8QX-TWLX", TOWELS, TOWELS[4:], "T5GX",
    "MID-T5GX-TESX", "Test Towels Ltd", "testtowels", "hiddenbrand", "hidenbrand", "absorbent", "turkey",
    # drafts
    "lampshade", "unfinished", DRAFT, DRAFT[4:], "T9QX", "IID-T9QX-DRFX",
]
SECRETS = ("Towel", "Hiddenbrand", "T8QX-", "T5GX-", "Lampshade", "T9QX-")


def test_unclaimed_and_unpublished_never_show():
    for q, answer in search(HIDDEN_QUERIES).items():
        assert not [s for s in SECRETS if s.lower() in str(answer).lower()], (q, answer)


def test_shown_after_claim():
    async def claim(db, towels):
        towels.claimed_at = NOW
        await db.flush()

    answers = search(["towels", "towls", "absorbent", HIDDEN[4:]], claim)
    assert all(iids(a) == [HIDDEN] for a in answers.values())
    assert mids(answers["towels"]) == [TOWELS]


def test_companies_without_membership_are_not_listed():
    async def lapse(db, towels):
        towels.claimed_at = NOW
        towels.registry_active, towels.registry_paid_until = False, date(2020, 1, 1)
        never = await add_company(db, "Neverpaid Example", None, "TR", registry_active=False, registry_paid_until=None)
        await add_company(db, "Pendingcheck Example", "MID-T6GX-TEST", "TR", status=CompanyStatus.pending)
        assert never.manufacturer_id is None
        await db.flush()

    answers = search(["test towels", "testt towls", TOWELS, "neverpaid", "neverpaix", "pendingcheck"], lapse)
    assert mids(answers["test towels"]) == [] and mids(answers["neverpaid"]) == [] and mids(answers["pendingcheck"]) == []
    assert "Neverpaid Example" not in answers["neverpaix"]["suggestions"]
    # The page of a lapsed manufacturer still opens, so its exact ID does too.
    assert answers[TOWELS]["id_match"] == {"type": "company", "id": TOWELS}


def test_lapsed_company_keeps_its_private_fields_private():
    """Its page hides the website, logo, legal name and brands, so search does too."""
    lapsed_id, product_id = "MID-T9GX-TEST", "IID-L2QX-LAPS"

    async def lapse(db, towels):
        c = await add_company(db, "Lapsed Example", lapsed_id, "DE", legal_name="Secretlegal GmbH",
                              brands=["Secretbrand"], website="https://secret.example.com",
                              logo_url="https://secret.example.com/logo.png", registry_active=False,
                              registry_paid_until=date(2020, 1, 1))
        await add_product(db, c, product_id, "Plain widget")

    hidden = ["secretlegal", "secretlegl", "secretbrand", "secret brand", "widget secretlegal"]
    answers = search([*hidden, lapsed_id, "lapsed", "lapsd example", "widget germany"], lapse)
    assert {q: iids(answers[q]) for q in hidden} == {q: [] for q in hidden}
    assert "secret" not in str(answers[lapsed_id]).lower()
    assert mids(answers[lapsed_id]) == [lapsed_id]
    # What the product page still shows about the company keeps working.
    assert all(iids(answers[q]) == [product_id] for q in ("lapsed", "lapsd example", "widget germany"))


def test_ranking():
    async def add(db, towels):
        c = await add_company(db, "Rank Example", "MID-T7GX-TEST", "DE")
        # Newest first is the worst match, so date order would fail this test.
        for age, (iid, name, brand, description) in enumerate([
            ("IID-R6QX-RANK", "Garden set", None, "Goes well with a kettle"),
            ("IID-R5QX-RANK", "Copper kettla", None, None),
            ("IID-R4QX-RANK", "Copper pot", "Kettle Works", None),
            ("IID-R3QX-RANK", "Copper kettle", None, None),
            ("IID-R7QX-RANK", "Lid for kettle", None, None),
            ("IID-R2QX-RANK", "Kettle with lid", None, None),
            ("IID-R1QX-RANK", "Kettle", None, None),
        ]):
            await add_product(db, c, iid, name, brand, age=age, description=description)

    answers = search(["kettle", "R3QX RANK", "copper kettle", "kettle with lid"], add)
    order = [i[4:6] for i in iids(answers["kettle"])]
    # exact name, starts with, word in name, brand; typo and description come last
    assert order[:2] == ["R1", "R2"] and set(order[2:4]) == {"R3", "R7"} and order[4] == "R4"
    assert set(order[5:]) == {"R5", "R6"}
    assert iids(answers["kettle with lid"])[0] == "IID-R2QX-RANK"
    assert answers["copper kettle"]["data"][0]["name"] == "Copper kettle"
    assert iids(answers["R3QX RANK"])[0] == "IID-R3QX-RANK"


def test_paging_and_old_response_shape():
    async def scenario(db):
        await fill(db)
        async with client_for(db) as c:
            pages = [(await c.get("/public/search", params={"q": "earrings", "per_page": 2, "page": n})).json()
                     for n in (1, 2)]
            too_far = await c.get("/public/search", params={"q": "earrings", "page": 10**19})
        assert too_far.status_code == 422
        assert [p["meta"] for p in pages] == [{"total": 3, "page": n, "per_page": 2} for n in (1, 2)]
        assert len({i for p in pages for i in iids(p)}) == 3
        assert set(pages[0]["data"][0]) == {
            "identification_id", "name", "category", "brand", "manufacturer", "cover_image"}

    run(scenario)


def test_works_without_the_extensions():
    """If the database refuses the extensions, search is plain matching instead of an error."""
    async def drop(db, towels):
        await db.execute(text("DROP FUNCTION search_norm(text) CASCADE"))

    answers = search(["moonstone", "gadget", "towels", "IID TL47 SMPL", "earings"], drop)
    assert iids(answers["moonstone"]) == [MOONSTONE]
    assert mids(answers["gadget"]) == [GADGET]
    assert answers["towels"]["data"] == []
    assert answers["IID TL47 SMPL"]["id_match"]["id"] == MOONSTONE
    assert answers["earings"]["data"] == []


def test_failed_search_setup_does_not_stop_startup(monkeypatch):
    monkeypatch.setattr(migrations, "SEARCH_MIGRATIONS", ("CREATE EXTENSION not_a_real_extension",))

    async def scenario(db):
        assert (await db.execute(text("SELECT 1"))).scalar() == 1

    run(scenario)  # runs the migrations first


def test_search_uses_the_indexes():
    async def scenario(db):
        await db.execute(text("SET LOCAL enable_seqscan = off"))
        for table in ("products", "companies", "product_translations"):
            for where in ("search_text LIKE '%moonstone%'", "'moonstne' <% search_text"):
                plan = "\n".join((await db.execute(text(f"EXPLAIN SELECT id FROM {table} WHERE {where}"))).scalars())
                assert f"ix_{table}_search_text" in plan, plan

    run(scenario)
