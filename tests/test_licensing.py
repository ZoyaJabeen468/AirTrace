"""Fix 4: provider licences are checked before anything is published."""

from __future__ import annotations

from airtrace.publish import licensing


def loc(provider, licence=None, owner=None):
    lics = [] if licence is None else [{"name": licence, "attribution": {"name": owner}}]
    return {"provider": {"name": provider}, "licenses": lics}


SEED = {
    "Acme": {"provider": "Acme", "licence": "CC BY 4.0", "licence_url": "https://x",
             "can_republish": "true"},
    "Gov": {"provider": "Gov", "licence": "not stated", "licence_url": "",
            "can_republish": "false"},
}  # fmt: skip


def test_matching_licences_pass():
    obs = licensing.observe([loc("Acme", "CC BY 4.0", "City Lab"), loc("Gov")])
    assert licensing.compare(obs, SEED) == ([], [])


def test_a_changed_licence_is_an_error():
    obs = licensing.observe([loc("Acme", "CC BY-NC 4.0", "City Lab")])
    errors, _ = licensing.compare(obs, SEED)
    assert errors and "CC BY-NC 4.0" in errors[0]


def test_a_mix_of_licences_for_one_provider_is_an_error():
    obs = licensing.observe([loc("Acme", "CC BY 4.0"), loc("Acme", "CC BY-SA 4.0")])
    assert licensing.compare(obs, SEED)[0]


def test_a_new_provider_is_a_warning_not_published():
    errors, warnings = licensing.compare(licensing.observe([loc("NewCo", "CC0 1.0")]), SEED)
    assert not errors and "NewCo" in warnings[0]


def test_owners_are_credited_but_placeholders_are_not():
    obs = licensing.observe(
        [loc("Acme", "CC BY 4.0", "City Lab"), loc("Acme", "CC BY 4.0", "Unknown Person")]
    )
    card = licensing.credits_markdown(obs, SEED)
    assert "monitor owners: City Lab" in card and "Unknown Person" not in card
    assert "| Gov | not stated | **no**" in card


def test_seed_marks_unlicensed_providers_not_republishable():
    for r in licensing.reviewed().values():
        if r["licence"] == licensing.NOT_STATED:
            assert r["can_republish"] == "false", r["provider"]
        else:
            assert r["licence_url"].startswith("https://"), r["provider"]


def test_copernicus_and_open_meteo_notices_are_in_the_card():
    from airtrace.publish import open_data

    note = open_data.LICENCE_NOTE
    assert "Contains modified Copernicus Atmosphere Monitoring Service information" in note
    assert "Neither the European Commission nor ECMWF is responsible" in note
    assert "Open-Meteo.com" in note and "NASA's Fire Information for Resource" in note
