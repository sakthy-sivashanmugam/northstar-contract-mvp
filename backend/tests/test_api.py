"""API tests (FastAPI TestClient) over the seed dataset dated relative to API_TODAY.

Seed offsets (days to end): 1008:-20  1004:12  1005:45  1006:75  1009:80
1007:90  1003:91  1010:200  1001:240  1002:400
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AlertLog, AlertStatus, AlertType, Contract, Supplier, User, UserRole
from tests.conftest import API_TODAY, TEST_PASSWORD

LOGIN = "/api/v1/auth/login"
CONTRACTS = "/api/v1/contracts"
SUMMARY = "/api/v1/contracts/expiry-summary"
PROCUREMENT_EMAIL = "priya.raman@northstar.example"

SOONEST_FIRST = [
    "NS-CON-1008", "NS-CON-1004", "NS-CON-1005", "NS-CON-1006", "NS-CON-1009",
    "NS-CON-1007", "NS-CON-1003", "NS-CON-1010", "NS-CON-1001", "NS-CON-1002",
]


@pytest.fixture
def auth(client: TestClient) -> dict[str, str]:
    resp = client.post(LOGIN, json={"email": PROCUREMENT_EMAIL, "password": TEST_PASSWORD})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _ids(body: dict[str, Any]) -> list[str]:
    return [item["contract_id"] for item in body["items"]]


def _pk(session: Session, contract_id: str) -> int:
    pk = session.scalar(select(Contract.id).where(Contract.contract_id == contract_id))
    assert pk is not None
    return pk


# --- Authentication ----------------------------------------------------------


def test_login_success_returns_token_and_user(client: TestClient) -> None:
    resp = client.post(LOGIN, json={"email": PROCUREMENT_EMAIL, "password": TEST_PASSWORD})
    assert resp.status_code == 200
    body = resp.json()
    assert body["token_type"] == "bearer"
    assert body["access_token"]
    assert body["expires_in"] > 0
    assert body["user"]["email"] == PROCUREMENT_EMAIL
    assert body["user"]["role"] == "PROCUREMENT_USER"
    assert "password" not in str(body["user"]).lower()


def test_login_is_case_insensitive_on_email(client: TestClient) -> None:
    resp = client.post(LOGIN, json={"email": PROCUREMENT_EMAIL.upper(), "password": TEST_PASSWORD})
    assert resp.status_code == 200


@pytest.mark.parametrize(
    "payload",
    [
        {"email": PROCUREMENT_EMAIL, "password": "wrong-password"},
        {"email": "nobody@northstar.example", "password": TEST_PASSWORD},
    ],
)
def test_invalid_login_returns_401(client: TestClient, payload: dict[str, str]) -> None:
    resp = client.post(LOGIN, json=payload)
    assert resp.status_code == 401
    assert resp.json() == {"detail": "Invalid email or password"}


def test_login_validates_body(client: TestClient) -> None:
    assert client.post(LOGIN, json={"email": PROCUREMENT_EMAIL}).status_code == 422


@pytest.mark.parametrize("path", [CONTRACTS, SUMMARY, f"{CONTRACTS}/1"])
def test_unauthenticated_requests_return_401(client: TestClient, path: str) -> None:
    resp = client.get(path)
    assert resp.status_code == 401
    assert resp.headers["www-authenticate"] == "Bearer"


def test_create_contract_returns_details_and_updates_list(
    client: TestClient, auth: dict[str, str], session: Session
) -> None:
    supplier = session.scalar(select(Supplier).where(Supplier.name == "Brightwave Cloud Services Ltd"))
    assert supplier is not None
    payload = {
        "title": "New cloud services agreement",
        "category": "Software",
        "supplier_id": supplier.id,
        "start_date": "2027-01-01",
        "end_date": "2028-01-01",
        "currency": "GBP",
        "renewal_type": "MANUAL_RENEWAL",
        "notice_period_days": 60,
        "contract_value": "12500.00",
    }

    response = client.post(CONTRACTS, json=payload, headers=auth)

    assert response.status_code == 201
    created = response.json()
    assert created["contract_id"] == "NS-CON-1011"
    assert created["supplier"]["id"] == supplier.id
    assert created["contract_value"] == "12500.00"
    assert created["notice_period_days"] == 60
    listed = client.get(CONTRACTS, headers=auth).json()
    assert listed["total"] == 11
    assert created["contract_id"] in _ids(listed)


def test_create_contract_defaults_renewal_type_when_omitted(
    client: TestClient, auth: dict[str, str], session: Session
) -> None:
    supplier = session.scalar(select(Supplier).where(Supplier.name == "Brightwave Cloud Services Ltd"))
    assert supplier is not None
    payload = {
        "title": "Contract without renewal type",
        "category": "Software",
        "supplier_id": supplier.id,
        "start_date": "2027-01-01",
        "end_date": "2028-01-01",
        "currency": "CHF",
        "notice_period_days": 30,
    }

    response = client.post(CONTRACTS, json=payload, headers=auth)

    assert response.status_code == 201
    assert response.json()["renewal_type"] == "MANUAL_RENEWAL"
    assert response.json()["currency"] == "CHF"


def test_create_contract_requires_non_nullable_fields(client: TestClient, auth: dict[str, str]) -> None:
    assert client.post(CONTRACTS, json={}, headers=auth).status_code == 422


def test_create_contract_rejects_owner_with_wrong_role(
    client: TestClient, auth: dict[str, str], session: Session
) -> None:
    supplier = session.scalar(select(Supplier).where(Supplier.name == "Brightwave Cloud Services Ltd"))
    business_owner = session.scalar(select(User).where(User.role == UserRole.BUSINESS_OWNER))
    assert supplier is not None
    assert business_owner is not None
    payload = {
        "title": "New cloud services agreement",
        "category": "Software",
        "supplier_id": supplier.id,
        "start_date": "2027-01-01",
        "end_date": "2028-01-01",
        "currency": "GBP",
        "renewal_type": "MANUAL_RENEWAL",
        "notice_period_days": 30,
        "procurement_owner_id": business_owner.id,
    }
    response = client.post(CONTRACTS, json=payload, headers=auth)
    assert response.status_code == 422
    assert "must be a procurement user" in response.json()["detail"]


def test_invalid_token_returns_401(client: TestClient) -> None:
    resp = client.get(CONTRACTS, headers={"Authorization": "Bearer not-a-real-token"})
    assert resp.status_code == 401


# --- Contract list -----------------------------------------------------------


def test_authenticated_list_returns_table_fields(client: TestClient, auth: dict[str, str]) -> None:
    resp = client.get(CONTRACTS, headers=auth)
    assert resp.status_code == 200
    body = resp.json()
    assert body["total"] == 10
    assert body["page"] == 1
    assert body["page_size"] == 20

    item = next(i for i in body["items"] if i["contract_id"] == "NS-CON-1007")
    assert item["supplier"]["name"] == "Harbourline Logistics"
    assert item["title"] == "Courier and Parcel Services"
    assert item["category"] == "Logistics"
    assert item["days_remaining"] == 90
    assert item["expiry_status"] == "EXPIRING_SOON"
    assert item["expiry_bucket"] == "61_90"
    assert item["procurement_owner"]["email"] == PROCUREMENT_EMAIL
    assert item["has_notice_period_warning"] is False
    assert {"start_date", "end_date"} <= item.keys()


def test_list_default_order_is_soonest_expiry_first(client: TestClient, auth: dict[str, str]) -> None:
    assert _ids(client.get(CONTRACTS, headers=auth).json()) == SOONEST_FIRST


def test_search_by_contract_id(client: TestClient, auth: dict[str, str]) -> None:
    body = client.get(CONTRACTS, params={"search": "ns-con-1007"}, headers=auth).json()
    assert _ids(body) == ["NS-CON-1007"]


def test_search_by_supplier_name(client: TestClient, auth: dict[str, str]) -> None:
    body = client.get(CONTRACTS, params={"search": "harbourline"}, headers=auth).json()
    assert _ids(body) == ["NS-CON-1007", "NS-CON-1003"]


def test_search_treats_wildcards_literally(client: TestClient, auth: dict[str, str]) -> None:
    body = client.get(CONTRACTS, params={"search": "%"}, headers=auth).json()
    assert body["total"] == 0


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        ("EXPIRED", ["NS-CON-1008"]),
        ("EXPIRING_SOON", ["NS-CON-1004", "NS-CON-1005", "NS-CON-1006", "NS-CON-1009", "NS-CON-1007"]),
        ("ACTIVE", ["NS-CON-1003", "NS-CON-1010", "NS-CON-1001", "NS-CON-1002"]),
    ],
)
def test_status_filter(client: TestClient, auth: dict[str, str], status: str, expected: list[str]) -> None:
    body = client.get(CONTRACTS, params={"status": status}, headers=auth).json()
    assert _ids(body) == expected
    assert all(i["expiry_status"] == status for i in body["items"])


def test_bucket_filter(client: TestClient, auth: dict[str, str]) -> None:
    body = client.get(CONTRACTS, params={"bucket": "61_90"}, headers=auth).json()
    assert _ids(body) == ["NS-CON-1006", "NS-CON-1009", "NS-CON-1007"]


def test_category_and_owner_filters(client: TestClient, auth: dict[str, str], session: Session) -> None:
    body = client.get(CONTRACTS, params={"category": "facilities"}, headers=auth).json()
    assert _ids(body) == ["NS-CON-1004", "NS-CON-1006", "NS-CON-1009"]

    owner_id = client.post(LOGIN, json={"email": PROCUREMENT_EMAIL, "password": TEST_PASSWORD}).json()["user"]["id"]
    body = client.get(CONTRACTS, params={"procurement_owner_id": owner_id}, headers=auth).json()
    assert _ids(body) == ["NS-CON-1004", "NS-CON-1007", "NS-CON-1001"]


def test_end_date_range_filter(client: TestClient, auth: dict[str, str]) -> None:
    params = {"end_date_from": "2027-03-15", "end_date_to": "2027-04-30"}  # +0 .. +46 days
    body = client.get(CONTRACTS, params=params, headers=auth).json()
    assert _ids(body) == ["NS-CON-1004", "NS-CON-1005"]


def test_filters_combine(client: TestClient, auth: dict[str, str]) -> None:
    params = {"status": "EXPIRING_SOON", "search": "meridian"}
    assert _ids(client.get(CONTRACTS, params=params, headers=auth).json()) == ["NS-CON-1006", "NS-CON-1009"]


def test_pagination(client: TestClient, auth: dict[str, str]) -> None:
    body = client.get(CONTRACTS, params={"page": 2, "page_size": 3}, headers=auth).json()
    assert body["total"] == 10
    assert body["page"] == 2
    assert body["page_size"] == 3
    assert _ids(body) == SOONEST_FIRST[3:6]

    beyond = client.get(CONTRACTS, params={"page": 5, "page_size": 3}, headers=auth).json()
    assert beyond["items"] == []
    assert beyond["total"] == 10


@pytest.mark.parametrize(
    "params",
    [
        {"page": 0},
        {"page_size": 101},
        {"status": "NOT_A_STATUS"},
        {"bucket": "0_99"},
        {"end_date_from": "not-a-date"},
        {"end_date_from": "2027-05-01", "end_date_to": "2027-04-01"},
    ],
)
def test_invalid_query_params_return_422(
    client: TestClient, auth: dict[str, str], params: dict[str, Any]
) -> None:
    assert client.get(CONTRACTS, params=params, headers=auth).status_code == 422


# --- Contract details ----------------------------------------------------------


def test_contract_details(client: TestClient, auth: dict[str, str], session: Session) -> None:
    resp = client.get(f"{CONTRACTS}/{_pk(session, 'NS-CON-1010')}", headers=auth)
    assert resp.status_code == 200
    body = resp.json()
    assert body["contract_id"] == "NS-CON-1010"
    assert body["supplier"]["name"] == "Fjordbyte Software AS"
    assert body["procurement_owner"]["email"] == "grace.okafor@northstar.example"
    assert body["business_owner"]["email"] == "daniel.moreau@northstar.example"
    assert body["contract_value"] == "750000.00"
    assert body["currency"] == "EUR"
    assert body["renewal_type"] == "AUTO_RENEWAL"
    assert body["notice_period_days"] == 180
    assert body["has_notice_period_warning"] is True
    assert "180 days" in body["notice_period_warning"]
    assert body["expiry_status"] == "ACTIVE"
    assert body["expiry_bucket"] is None
    assert body["days_remaining"] == 200
    assert body["alert_history"] == []


def test_contract_details_missing_owner_and_alert_history(
    client: TestClient, auth: dict[str, str], session: Session
) -> None:
    pk = _pk(session, "NS-CON-1009")
    session.add(
        AlertLog(contract_db_id=pk, alert_type=AlertType.EXPIRY_90_DAY, status=AlertStatus.FAILED,
                 recipient_email="procurement-shared@northstar.example", used_fallback=True,
                 error_message="internal detail")
    )
    session.flush()

    body = client.get(f"{CONTRACTS}/{pk}", headers=auth).json()
    assert body["procurement_owner"] is None
    assert body["expiry_bucket"] == "61_90"
    assert len(body["alert_history"]) == 1
    alert = body["alert_history"][0]
    assert alert["status"] == "FAILED"
    assert alert["used_fallback"] is True
    assert alert["recipient_email"] == "procurement-shared@northstar.example"
    assert "error_message" not in alert


def test_missing_contract_returns_404(client: TestClient, auth: dict[str, str]) -> None:
    resp = client.get(f"{CONTRACTS}/999999999", headers=auth)
    assert resp.status_code == 404
    assert resp.json() == {"detail": "Contract not found"}


def test_non_numeric_contract_id_returns_422(client: TestClient, auth: dict[str, str]) -> None:
    assert client.get(f"{CONTRACTS}/NS-CON-1007", headers=auth).status_code == 422


OVERSIZED_IDS = [2_147_483_648, 2**40, 2**63]


@pytest.mark.parametrize("oversized_id", OVERSIZED_IDS)
def test_oversized_contract_id_returns_422(
    client: TestClient, auth: dict[str, str], oversized_id: int
) -> None:
    assert client.get(f"{CONTRACTS}/{oversized_id}", headers=auth).status_code == 422


@pytest.mark.parametrize("oversized_id", OVERSIZED_IDS)
def test_oversized_procurement_owner_id_returns_422(
    client: TestClient, auth: dict[str, str], oversized_id: int
) -> None:
    resp = client.get(CONTRACTS, params={"procurement_owner_id": oversized_id}, headers=auth)
    assert resp.status_code == 422


def test_max_int_contract_id_is_accepted_and_not_found(client: TestClient, auth: dict[str, str]) -> None:
    assert client.get(f"{CONTRACTS}/2147483647", headers=auth).status_code == 404


# --- Expiry summary -------------------------------------------------------------


def test_expiry_summary(client: TestClient, auth: dict[str, str]) -> None:
    resp = client.get(SUMMARY, headers=auth)
    assert resp.status_code == 200
    assert resp.json() == {
        "expiring_0_30": 1,
        "expiring_31_60": 1,
        "expiring_61_90": 3,
        "expired": 1,
        "active": 4,
        "total": 10,
        "as_of": API_TODAY.isoformat(),
    }


# --- Security ------------------------------------------------------------------


def test_responses_never_include_password_hash(
    client: TestClient, auth: dict[str, str], session: Session
) -> None:
    pk = _pk(session, "NS-CON-1007")
    for path in (CONTRACTS, f"{CONTRACTS}/{pk}"):
        assert "password" not in client.get(path, headers=auth).text.lower()


def test_cors_allows_only_configured_origin(client: TestClient) -> None:
    allowed = client.options(LOGIN, headers={"Origin": "http://localhost:5173",
                                             "Access-Control-Request-Method": "POST"})
    assert allowed.headers.get("access-control-allow-origin") == "http://localhost:5173"
    blocked = client.options(LOGIN, headers={"Origin": "https://evil.example",
                                             "Access-Control-Request-Method": "POST"})
    assert "access-control-allow-origin" not in blocked.headers
