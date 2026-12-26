"""We confirm registration only: no company is ever called verified."""

from app.services.verification import LEVEL_LABELS, level_for, verified_attributes

ALL_PASSED = {
    "corporate_email": True, "email_domain_matches_website": True, "website_live": True,
    "company_name_on_website": True, "domain_age_days": 800,
}


def test_every_company_is_registered_manufacturer():
    for score, checks in ((None, None), (0, {}), (50, {"website_live": True}), (100, ALL_PASSED)):
        assert LEVEL_LABELS[level_for(score, checks)] == "Registered Manufacturer"
    assert set(LEVEL_LABELS.values()) == {"Registered Manufacturer"}


def test_registry_details_are_plain_facts():
    facts = verified_attributes(ALL_PASSED)
    assert facts[-1] == "Domain age: 2+ years"
    assert len(facts) == 5 and "verif" not in " ".join(facts).lower()
    assert verified_attributes({"domain_age_days": 400}) == ["Domain age: 1+ year"]
