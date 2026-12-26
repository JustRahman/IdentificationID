"""Prepared pages (hidden until claimed) and forgot / change password."""

import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from unittest.mock import AsyncMock

import pytest
from sqlalchemy import select

import app.api.auth.router as auth_router
import app.api.companies.router as companies_router
import app.api.prepared.router as prepared_router
from app.core.config import settings
from app.core.security import hash_password, session_tokens
from app.models import (
    AgreementAcceptance, AuditLog, Company, DocType, Product, ProductDocument, ProductStatus,
    ProductTranslation, User, UserRole,
)
from app.models.one_time_token import OneTimeToken
from app.services import indexnow, rate_limit
from tests.db import requires_db, run
from tests.test_legal import ACCEPT, _clear_overrides, client_for  # noqa: F401 (fixture)

pytestmark = requires_db

PASSWORD = "a-long-test-password"
AGREEMENT = {**ACCEPT, "billing_period": None}


@pytest.fixture(autouse=True)
def _setup(monkeypatch):
    rate_limit._hits.clear()
    # Any address counts as pinged; nothing is sent.
    pings: list[str] = []
    monkeypatch.setattr(indexnow, "notify", lambda *paths: pings.extend(paths))
    # The real one opens its own database session and looks at real websites.
    monkeypatch.setattr(prepared_router, "run_checks_after_claim", AsyncMock())
    yield pings


@pytest.fixture
def sent(monkeypatch):
    """Emails that would have been sent, as (kind, to, token)."""
    out: list[tuple[str, str, str]] = []

    def fake(kind):
        async def send(to, token):
            out.append((kind, to, token))
        return send

    monkeypatch.setattr(auth_router, "send_password_reset_email", fake("reset"))
    monkeypatch.setattr(prepared_router, "send_verification_email", fake("verify"))
    return out


def new_email():
    return f"owner-{uuid.uuid4().hex[:8]}@example.com"


async def make_user(db, role=UserRole.manufacturer, password=None):
    user = User(email=new_email(), role=role, is_active=True,
                password_hash=hash_password(password) if password else None)
    db.add(user)
    await db.flush()
    return user


async def prepare(db, admin, email=None):
    """Prepare a company through the API, add one published product. Returns (company, product, email)."""
    email = email or new_email()
    async with client_for(db, admin) as c:
        r = await c.post("/admin/prepared", json={
            "company_name": f"Example Maker {uuid.uuid4().hex[:6]}", "country_code": "tr",
            "website": "example.com", "contact_email": email,
        })
        assert r.status_code == 200, r.text
        company = await db.get(Company, uuid.UUID(r.json()["data"]["id"]))
        c.headers["X-Prepared-Company"] = str(company.id)
        r = await c.post("/manufacturer/products", json={"name": "Example Towel", "category": "home"})
        assert r.status_code == 200, r.text
        product = await db.get(Product, uuid.UUID(r.json()["id"]))
        db.add_all([
            ProductTranslation(product_id=product.id, lang="en", short_description="Soft"),
            ProductDocument(product_id=product.id, doc_type=DocType.manual, title="Care guide"),
        ])
        await db.flush()
        r = await c.post(f"/manufacturer/products/{product.id}/publish")
        assert r.status_code == 200, r.text
        assert product.status == ProductStatus.published
    return company, product, email


async def claim_link(db, admin, company):
    async with client_for(db, admin) as c:
        r = await c.post(f"/admin/prepared/{company.id}/claim-link")
        assert r.status_code == 200, r.text
        url = r.json()["data"]["url"]
    assert url.startswith(f"{settings.frontend_url}/claim/")
    return url.rsplit("/", 1)[1]


async def status_of(db, admin, company):
    async with client_for(db, admin) as c:
        rows = (await c.get("/admin/prepared")).json()["data"]
    return next(r for r in rows if r["id"] == str(company.id))["status"]


async def public_view(db, company, product):
    """Every public place the company or product could show up."""
    async with client_for(db) as c:
        iid = product.identification_id
        found = {
            "product": (await c.get(f"/public/products/{iid}")).status_code == 200,
            "search": iid in (await c.get("/public/search", params={"q": company.display_name})).text,
            "featured": iid in (await c.get("/public/featured", params={"limit": 24})).text,
            "registry": company.display_name in (await c.get("/public/companies")).text,
            "sitemap": iid in (await c.get("/public/sitemap")).text,
            "report": (await c.post("/public/reports", json={
                "target_type": "product", "target_id": iid, "reason": "other", "message": "Just a test",
            })).status_code == 200,
        }
        if company.manufacturer_id:
            found["manufacturer"] = (
                await c.get(f"/public/manufacturers/{company.manufacturer_id}")).status_code == 200
    return found


# --- Prepared company stays private ---

def test_prepared_company_is_hidden_everywhere(_setup):
    async def scenario(db):
        admin = await make_user(db, UserRole.admin)
        company, product, _ = await prepare(db, admin)
        assert company.is_unclaimed and company.manufacturer_id is None
        assert not any((await public_view(db, company, product)).values())
        # Even an ID on the company would not make it public.
        company.manufacturer_id = f"MID-T{uuid.uuid4().hex[:3].upper()}-TEST"
        company.registry_active = True
        await db.flush()
        assert not any((await public_view(db, company, product)).values())
        assert _setup == []  # no IndexNow ping

    run(scenario)


def test_show_demo_content_does_not_reveal_prepared(monkeypatch):
    monkeypatch.setattr(settings, "show_demo_content", True)

    async def scenario(db):
        admin = await make_user(db, UserRole.admin)
        company, product, _ = await prepare(db, admin)
        assert not any((await public_view(db, company, product)).values())

    run(scenario)


def test_placeholder_cannot_log_in(sent):
    async def scenario(db):
        admin = await make_user(db, UserRole.admin)
        company, _, contact = await prepare(db, admin)
        owner = await db.get(User, company.owner_user_id)
        assert owner.password_hash is None and owner.is_active is False
        # Same check with an ordinary-looking address and an active user.
        plain = await make_user(db)
        async with client_for(db) as c:
            for email in (owner.email, contact, plain.email):
                for password in ("", "None", PASSWORD):
                    r = await c.post("/auth/login", json={"email": email, "password": password})
                    assert r.status_code in (401, 422), r.text
            # A password reset is not a way around the claim link.
            for email in (contact, plain.email):
                assert (await c.post("/auth/password/forgot", json={"email": email})).status_code == 200
        assert sent == []
        async with client_for(db, owner) as c:  # a token for the placeholder would not work either
            assert (await c.get("/auth/me")).status_code == 401

    run(scenario)


# --- Editing as the company ---

def test_admin_edits_are_audited_and_only_for_unclaimed():
    async def scenario(db):
        admin = await make_user(db, UserRole.admin)
        company, product, email = await prepare(db, admin)
        actors = (await db.execute(select(AuditLog.actor_user_id).where(
            AuditLog.entity_id.in_([str(company.id), str(product.id)])))).scalars().all()
        assert actors and set(actors) == {admin.id}

        edit = {"X-Prepared-Company": str(company.id)}
        async with client_for(db, admin) as c:
            r = await c.put("/manufacturer/company", json={"description": "We make towels"}, headers=edit)
            assert r.status_code == 200 and r.json()["trust_score"] is None
            # The header is ignored outside the editor: no agreement for the company.
            await c.post("/manufacturer/agreement/accept", json=AGREEMENT, headers=edit)
            assert (await c.post("/billing/registry/founding", headers=edit)).status_code == 404
        rows = (await db.execute(select(AgreementAcceptance).where(
            (AgreementAcceptance.company_id == company.id)
            | (AgreementAcceptance.user_id == company.owner_user_id)))).scalars().all()
        assert rows == []

        other = await make_user(db)
        async with client_for(db, other) as c:  # not an admin
            assert (await c.get("/manufacturer/company", headers=edit)).status_code == 403
            assert (await c.get("/admin/prepared")).status_code == 403

        normal = Company(owner_user_id=other.id, legal_name="Normal", display_name="Normal", country_code="CA")
        db.add(normal)
        token = await claim_link(db, admin, company)
        async with client_for(db) as c:
            r = await c.post("/claim", json={"token": token, "email": email, "password": PASSWORD, "agreement": AGREEMENT})
            assert r.status_code == 200, r.text
        async with client_for(db, admin) as c:
            for target in (company, normal):  # claimed, and never prepared
                r = await c.put("/manufacturer/company", json={"description": "x"},
                                headers={"X-Prepared-Company": str(target.id)})
                assert r.status_code == 403
            assert (await c.post(f"/admin/prepared/{company.id}/claim-link")).status_code == 409
            assert (await c.post(f"/admin/prepared/{normal.id}/claim-link")).status_code == 404

    run(scenario)


# --- Claim ---

def test_claim_makes_page_public_and_login_work(_setup, sent):
    async def scenario(db):
        admin = await make_user(db, UserRole.admin)
        company, product, email = await prepare(db, admin)
        assert await status_of(db, admin, company) == "prepared"
        token = await claim_link(db, admin, company)
        assert await status_of(db, admin, company) == "link_sent"
        stored = (await db.execute(select(OneTimeToken).where(
            OneTimeToken.user_id == company.owner_user_id))).scalar_one()
        assert token not in (stored.token_hash, stored.email)
        assert timedelta(days=29) < stored.expires_at - datetime.now(timezone.utc) <= timedelta(days=30)

        async with client_for(db, admin) as c:  # our own look doesn't count as "Opened"
            assert (await c.post("/claim/view", json={"token": token})).status_code == 200
        assert await status_of(db, admin, company) == "link_sent"

        async with client_for(db) as c:
            data = (await c.post("/claim/view", json={"token": token})).json()["data"]
            assert data["email"] == email
            assert data["company"]["display_name"] == company.display_name
            assert data["company"]["verification_label"] == "Registered Manufacturer"
            assert [p["identification_id"] for p in data["products"]] == [product.identification_id]
            assert await status_of(db, admin, company) == "opened"

            c.headers["User-Agent"] = "claimant-browser"
            r = await c.post("/claim", json={"token": token, "email": email.upper().replace("EXAMPLE.COM", "example.com"),
                "password": PASSWORD, "agreement": AGREEMENT})
            assert r.status_code == 200, r.text
            me = await c.get("/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"})
            assert me.json()["id"] == str(company.owner_user_id)
            assert me.json()["email_verified_at"]
            login = await c.post("/auth/login", json={"email": me.json()["email"], "password": PASSWORD})
            assert login.status_code == 200 and login.json()["access_token"]

            # Single use.
            for r in (await c.post("/claim/view", json={"token": token}),
                      await c.post("/claim", json={"token": token, "email": new_email(), "password": PASSWORD, "agreement": AGREEMENT})):
                assert r.status_code == 410 and "already been used" in r.json()["error"]["message"]

        assert await status_of(db, admin, company) == "claimed"
        assert company.manufacturer_id and company.registry_active
        assert company.founding_member_since and str(company.registry_paid_until) == settings.founding_free_until
        assert all((await public_view(db, company, product)).values())
        assert f"/p/{product.identification_id}" in _setup
        assert sent == []  # the address is already confirmed

        accepted = (await db.execute(select(AgreementAcceptance).where(
            AgreementAcceptance.user_id == company.owner_user_id))).scalar_one()
        assert accepted.company_id == company.id
        assert accepted.authorized_person_name == ACCEPT["authorized_person_name"]
        assert accepted.checkbox_text.startswith(
            f"I confirm that I am authorized to act on behalf of {company.legal_name}")
        assert accepted.user_agent == "claimant-browser" and accepted.ip_address

    run(scenario)


def test_claim_with_other_email_must_verify_it(sent):
    async def scenario(db):
        admin = await make_user(db, UserRole.admin)
        company, _, _ = await prepare(db, admin)
        token = await claim_link(db, admin, company)
        other = new_email()
        async with client_for(db) as c:
            r = await c.post("/claim", json={"token": token, "email": other, "password": PASSWORD, "agreement": AGREEMENT})
            assert r.status_code == 200, r.text
            owner = await db.get(User, company.owner_user_id)
            assert owner.email == other and owner.email_verified_at is None
            assert [(kind, to) for kind, to, _ in sent] == [("verify", other)]
            assert (await c.post("/auth/email/verify", params={"token": sent[0][2]})).status_code == 200
        assert owner.email_verified_at

    run(scenario)


def test_claim_rejects_bad_input():
    async def scenario(db):
        admin = await make_user(db, UserRole.admin)
        existing = await make_user(db, password=PASSWORD)
        company, _, email = await prepare(db, admin)
        token = await claim_link(db, admin, company)
        good = {"email": email, "password": PASSWORD, "agreement": AGREEMENT}
        async with client_for(db) as c:
            for body, status in (
                ({**good, "email": existing.email}, 409),
                ({**good, "password": "too-short"}, 422),
                ({"email": email, "password": PASSWORD}, 422),  # agreement not ticked
                ({**good, "agreement": {**AGREEMENT, "document_hash": "old"}}, 422),
            ):
                r = await c.post("/claim", json={**body, "token": token})
                assert r.status_code == status, r.text
            assert company.is_unclaimed
            assert (await c.post("/claim", json={**good, "token": token})).status_code == 200  # still works
        async with client_for(db, admin) as c:
            r = await c.post("/admin/prepared", json={
                "company_name": "Second", "country_code": "TR", "contact_email": existing.email})
            assert r.status_code == 409

    run(scenario)


def test_expired_replaced_and_unknown_links_rejected():
    async def scenario(db):
        admin = await make_user(db, UserRole.admin)
        company, _, email = await prepare(db, admin)
        body = {"email": email, "password": PASSWORD, "agreement": AGREEMENT}
        first = await claim_link(db, admin, company)
        second = await claim_link(db, admin, company)
        row = (await db.execute(select(OneTimeToken).where(
            OneTimeToken.user_id == company.owner_user_id, OneTimeToken.revoked_at.is_(None)))).scalar_one()
        async with client_for(db) as c:
            assert (await c.post("/claim/view", json={"token": second})).status_code == 200
            row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            await db.flush()
            for token in (first, second, "not-a-token"):
                for r in (await c.post("/claim/view", json={"token": token}), await c.post("/claim", json={**body, "token": token})):
                    assert r.status_code == 410
                    assert "hello@identificationid.com" in r.json()["error"]["message"]
        assert company.is_unclaimed

    run(scenario)


def test_claim_works_after_free_offer_ended(monkeypatch):
    monkeypatch.setattr(settings, "founding_free_until", "2020-01-01")

    async def scenario(db):
        admin = await make_user(db, UserRole.admin)
        company, _, email = await prepare(db, admin)
        token = await claim_link(db, admin, company)
        async with client_for(db) as c:
            assert (await c.post("/claim/view", json={"token": token})).json()["data"]["free_until"] is None
            r = await c.post("/claim", json={"token": token, "email": email, "password": PASSWORD, "agreement": AGREEMENT})
            assert r.status_code == 200
        assert company.claimed_at and not company.registry_active and company.manufacturer_id is None

    run(scenario)


def test_claim_is_rate_limited():
    async def scenario(db):
        async with client_for(db) as c:
            body = {"email": new_email(), "password": PASSWORD, "agreement": AGREEMENT}
            codes = [(await c.post("/claim", json={**body, "token": "guess"})).status_code for _ in range(11)]
        assert codes == [410] * 10 + [429]

    run(scenario)


def test_profile_checks_run_only_after_claim(monkeypatch):
    evaluate = AsyncMock(return_value={"score": 80, "checks": {"website_live": True}})
    monkeypatch.setattr(companies_router, "evaluate_company", evaluate)
    monkeypatch.setattr(prepared_router, "run_checks_after_claim", companies_router.run_checks_after_claim)

    async def scenario(db):
        @asynccontextmanager
        async def same_session():
            yield db

        monkeypatch.setattr(companies_router, "AsyncSessionLocal", same_session)
        monkeypatch.setattr(db, "commit", db.flush)  # nothing from a test stays in the database

        admin = await make_user(db, UserRole.admin)
        company, _, email = await prepare(db, admin)
        async with client_for(db, admin) as c:
            c.headers["X-Prepared-Company"] = str(company.id)
            for r in (await c.get("/manufacturer/company"),
                      await c.put("/manufacturer/company", json={"website": "https://example.com"}),
                      await c.post("/manufacturer/company/verify")):
                assert r.status_code == 200, r.text
        token = await claim_link(db, admin, company)
        async with client_for(db) as c:
            data = (await c.post("/claim/view", json={"token": token})).json()["data"]
            assert data["company"]["verified_attributes"] == []
            evaluate.assert_not_awaited()
            assert company.trust_score is None and company.trust_checks is None

            r = await c.post("/claim", json={
                "token": token, "email": email, "password": PASSWORD, "agreement": AGREEMENT})
            assert r.status_code == 200, r.text
        evaluate.assert_awaited_once()
        assert evaluate.await_args.kwargs["website"] == "https://example.com"
        assert company.trust_score == 80 and company.trust_checked_at

    run(scenario)


# --- Passwords ---

def test_forgot_password_flow(sent):
    async def scenario(db):
        user = await make_user(db, password="the-old-password")
        user_admin = await make_user(db, UserRole.admin, password="the-old-password")
        async with client_for(db) as c:
            old = (await c.post("/auth/login", json={
                "email": user.email, "password": "the-old-password"})).json()
            answers = [
                (await c.post("/auth/password/forgot", json={"email": e})).json()
                for e in (user.email, "nobody@example.com", user_admin.email)
            ]
            assert answers[0] == answers[1] == answers[2]
            assert [(kind, to) for kind, to, _ in sent] == [("reset", user.email)]
            await c.post("/auth/password/forgot", json={"email": user.email})
            first, token = sent[0][2], sent[1][2]
            row = (await db.execute(select(OneTimeToken).where(
                OneTimeToken.user_id == user.id, OneTimeToken.revoked_at.is_(None)))).scalar_one()
            assert row.token_hash != token
            assert row.expires_at - datetime.now(timezone.utc) <= timedelta(hours=1)

            async def reset(t, password=PASSWORD):
                return (await c.post("/auth/password/reset", json={
                    "token": t, "new_password": password})).status_code

            assert await reset(first) == 422  # replaced by the newer link
            assert await reset(token, "short") == 422
            assert await reset(token) == 200
            assert await reset(token) == 422  # single use

            async def login(password):
                return (await c.post("/auth/login", json={
                    "email": user.email, "password": password})).status_code

            assert await login("the-old-password") == 401
            assert await login(PASSWORD) == 200

            # Sessions from before the reset stop working.
            r = await c.get("/auth/me", headers={"Authorization": f"Bearer {old['access_token']}"})
            assert r.status_code == 401
            r = await c.post("/auth/refresh", json={"refresh_token": old["refresh_token"]})
            assert r.status_code == 401
            # So do tokens from a login that had read the user before the reset but finished after it.
            late = session_tokens(SimpleNamespace(id=user.id, session_version=0))
            r = await c.post("/auth/refresh", json={"refresh_token": late["refresh_token"]})
            assert r.status_code == 401

    run(scenario)


def test_expired_reset_link_and_wrong_purpose_rejected(sent):
    async def scenario(db):
        user = await make_user(db, password="the-old-password")
        admin = await make_user(db, UserRole.admin)
        company, _, _ = await prepare(db, admin)
        claim_token = await claim_link(db, admin, company)
        async with client_for(db) as c:
            await c.post("/auth/password/forgot", json={"email": user.email})
            token = sent[0][2]
            row = (await db.execute(select(OneTimeToken).where(
                OneTimeToken.user_id == user.id))).scalar_one()
            assert (await c.post("/claim/view", json={"token": token})).status_code == 410
            row.expires_at = datetime.now(timezone.utc) - timedelta(seconds=1)
            await db.flush()
            for t in (token, claim_token):
                r = await c.post("/auth/password/reset", json={"token": t, "new_password": PASSWORD})
                assert r.status_code == 422

    run(scenario)


def test_forgot_password_is_rate_limited(sent):
    async def scenario(db):
        user = await make_user(db, password="the-old-password")
        async with client_for(db) as c:
            codes = [(await c.post("/auth/password/forgot", json={"email": user.email})).status_code
                     for _ in range(11)]
        assert codes == [200] * 10 + [429]
        assert len(sent) == 3  # at most three emails an hour to one address

    run(scenario)


def test_change_password():
    async def scenario(db):
        user = await make_user(db, password="the-old-password")
        async with client_for(db, user) as c:
            wrong = await c.post("/auth/password/change", json={
                "current_password": "not-it-at-all", "new_password": PASSWORD})
            assert wrong.status_code == 422
            r = await c.post("/auth/password/change", json={
                "current_password": "the-old-password", "new_password": PASSWORD})
            assert r.status_code == 200, r.text
            me = await c.get("/auth/me", headers={"Authorization": f"Bearer {r.json()['access_token']}"})
            assert me.status_code == 200
            login = await c.post("/auth/login", json={"email": user.email, "password": PASSWORD})
            assert login.status_code == 200

    run(scenario)
