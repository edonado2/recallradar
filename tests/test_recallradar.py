import pytest
from fastapi.testclient import TestClient

from recallradar.allergens import ALLERGENS, detect, is_undeclared
from recallradar.app import app
from recallradar.db import SEED_PATH, connect, save_profile
from recallradar.ingest import normalize
from recallradar.match import matching_recalls, recall_matches

SAMPLE = {
    "recall_number": "F-0001-2026", "status": "Ongoing", "classification": "Class II",
    "product_description": "Mana Bakery Hoagie Rolls, 6 pack",
    "reason_for_recall": "Contains undeclared sesame and milk",
    "recalling_firm": "Mana Bakery", "state": "TX",
    "distribution_pattern": "TX, OK, and LA.", "recall_initiation_date": "20261001",
    "allergens": "milk,sesame",
}


def test_detects_allergens():
    assert set(detect("Undeclared milk, soy, and tree nuts")) >= {"milk", "soy", "tree nut"}
    assert ALLERGENS[0] == "milk"
    assert detect("no allergen here") == []


def test_undeclared_flag():
    assert is_undeclared("Contains undeclared sesame")
    assert not is_undeclared("Product contaminated with listeria")


def test_match_requires_profile_allergen():
    profile = {"allergens": ["peanut"], "keywords": [], "state": ""}
    assert recall_matches(SAMPLE, profile) is None
    profile["allergens"] = ["sesame"]
    assert "sesame" in recall_matches(SAMPLE, profile)


def test_match_honors_state_keywords_and_terminal_status():
    profile = {"allergens": ["sesame"], "keywords": ["mana"], "state": "TX"}
    assert recall_matches(SAMPLE, profile)
    assert recall_matches(SAMPLE, {**profile, "state": "FL"}) is None
    assert recall_matches(SAMPLE, {**profile, "keywords": ["unrelated"]}) is None
    assert recall_matches({**SAMPLE, "status": "Terminated"}, profile) is None


def test_matching_recalls_sorted_newest_first():
    older = {**SAMPLE, "recall_number": "F-0000-2025", "recall_initiation_date": "20250101"}
    profile = {"allergens": ["sesame"], "keywords": [], "state": ""}
    assert [r["recall_number"] for r in matching_recalls([older, SAMPLE], profile)] == [
        "F-0001-2026", "F-0000-2025"
    ]


def test_normalize_from_fda_shape():
    row = normalize({"recall_number": "F-2", "reason_for_recall": "Undeclared wheat"})
    assert row["allergens"] == "wheat"
    assert row["recall_number"] == "F-2"


def test_seed_fixture_is_real_shape():
    import json
    rows = json.loads(SEED_PATH.read_text())
    assert len(rows) >= 3
    assert all("recall_number" in row and "reason_for_recall" in row for row in rows)


@pytest.fixture
def client():
    with TestClient(app) as test_client:
        yield test_client


def test_api_and_pages(client):
    assert client.get("/").status_code == 200
    assert client.get("/profile").status_code == 200
    assert client.get("/alerts").status_code == 200
    listing = client.get("/recalls").json()
    assert listing["count"] >= 3
    detail = client.get(f"/recalls/{listing['results'][0]['recall_number']}")
    assert detail.status_code == 200
    assert client.get("/recalls/does-not-exist").status_code == 404


def test_profile_update_and_alerts(client):
    con = connect()
    save_profile(con, {"id": "demo", "name": "Test", "allergens": ["sesame"],
                       "keywords": [], "state": "", "email": ""})
    con.close()
    response = client.post("/profile", data={
        "name": "Test", "allergens": ["sesame"], "keywords": "", "state": "", "email": "",
    }, follow_redirects=False)
    assert response.status_code == 303
    payload = client.get("/api/alerts").json()
    assert payload["profile"] == "Test"
    assert payload["count"] >= 1
