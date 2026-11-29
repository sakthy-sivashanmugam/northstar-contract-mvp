"""API tests for GET /api/v1/lookups over the seed dataset."""

from fastapi.testclient import TestClient

from tests.conftest import TEST_PASSWORD

LOOKUPS = "/api/v1/lookups"


def _auth(client: TestClient) -> dict[str, str]:
    resp = client.post(
        "/api/v1/auth/login",
        json={"email": "priya.raman@northstar.example", "password": TEST_PASSWORD},
    )
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def test_lookups_requires_authentication(client: TestClient) -> None:
    resp = client.get(LOOKUPS)
    assert resp.status_code == 401
    assert resp.headers["www-authenticate"] == "Bearer"


def test_lookups_returns_distinct_sorted_categories(client: TestClient) -> None:
    body = client.get(LOOKUPS, headers=_auth(client)).json()
    assert body["categories"] == ["Facilities", "IT Infrastructure", "Logistics", "Office Supplies", "Software"]


def test_lookups_lists_only_assigned_procurement_owners(client: TestClient) -> None:
    body = client.get(LOOKUPS, headers=_auth(client)).json()
    # Business Owners are never Procurement Owners in the seed, and NS-CON-1009's
    # missing owner must not produce an empty / "Not assigned" option.
    assert [o["full_name"] for o in body["procurement_owners"]] == ["Grace Okafor", "Priya Raman", "Tom Ellis"]
    assert all(set(o) == {"id", "full_name"} for o in body["procurement_owners"])


def test_lookups_include_create_form_options(client: TestClient) -> None:
    body = client.get(LOOKUPS, headers=_auth(client)).json()
    assert len(body["suppliers"]) == 6
    assert len(body["procurement_owner_options"]) == 3
    assert len(body["business_owner_options"]) == 3
    assert {supplier["name"] for supplier in body["suppliers"]} >= {"Brightwave Cloud Services Ltd"}


def test_owner_ids_from_lookups_filter_the_contract_list(client: TestClient) -> None:
    headers = _auth(client)
    owners = client.get(LOOKUPS, headers=headers).json()["procurement_owners"]
    priya = next(o for o in owners if o["full_name"] == "Priya Raman")
    body = client.get("/api/v1/contracts", params={"procurement_owner_id": priya["id"]}, headers=headers).json()
    assert body["total"] == 3


def test_lookups_never_expose_emails_or_passwords(client: TestClient) -> None:
    text = client.get(LOOKUPS, headers=_auth(client)).text.lower()
    assert "@" not in text
    assert "password" not in text
