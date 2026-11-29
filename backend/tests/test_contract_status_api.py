"""API tests for the user-facing contract status (New / In-progress / Active / Expired).

Seed (relative to API_TODAY): 1002 stored NEW (ends +400d), 1004 stored
IN_PROGRESS (+12d), 1008 stored ACTIVE but ended -20d (so EXPIRED); every
other seed contract is stored ACTIVE and has not ended.
"""

from typing import Any

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import AuditLog, Contract, LifecycleStatus, Supplier
from app.services.contracts import STATUS_CHANGED_EVENT
from tests.conftest import TEST_PASSWORD

LOGIN = "/api/v1/auth/login"
CONTRACTS = "/api/v1/contracts"


@pytest.fixture
def auth(client: TestClient) -> dict[str, str]:
    resp = client.post(LOGIN, json={"email": "priya.raman@northstar.example", "password": TEST_PASSWORD})
    assert resp.status_code == 200
    return {"Authorization": f"Bearer {resp.json()['access_token']}"}


def _ids(body: dict[str, Any]) -> list[str]:
    return [item["contract_id"] for item in body["items"]]


def _pk(session: Session, contract_id: str) -> int:
    pk = session.scalar(select(Contract.id).where(Contract.contract_id == contract_id))
    assert pk is not None
    return pk


def _status_url(pk: int) -> str:
    return f"{CONTRACTS}/{pk}/status"


def test_list_shows_stored_status_and_expired_from_end_date(client: TestClient, auth: dict[str, str]) -> None:
    items = {i["contract_id"]: i["status"] for i in client.get(CONTRACTS, headers=auth).json()["items"]}
    assert items["NS-CON-1002"] == "NEW"
    assert items["NS-CON-1004"] == "IN_PROGRESS"
    assert items["NS-CON-1001"] == "ACTIVE"
    assert items["NS-CON-1008"] == "EXPIRED"


@pytest.mark.parametrize(
    ("status", "expected"),
    [
        ("NEW", ["NS-CON-1002"]),
        ("IN_PROGRESS", ["NS-CON-1004"]),
        ("EXPIRED", ["NS-CON-1008"]),
        (
            "ACTIVE",
            ["NS-CON-1005", "NS-CON-1006", "NS-CON-1009", "NS-CON-1007", "NS-CON-1003", "NS-CON-1010", "NS-CON-1001"],
        ),
    ],
)
def test_filter_by_contract_status(
    client: TestClient, auth: dict[str, str], status: str, expected: list[str]
) -> None:
    body = client.get(CONTRACTS, params={"contract_status": status}, headers=auth).json()
    assert _ids(body) == expected
    assert body["total"] == len(expected)


def test_contract_status_filter_combines_with_bucket(client: TestClient, auth: dict[str, str]) -> None:
    params = {"contract_status": "IN_PROGRESS", "bucket": "0_30"}
    assert _ids(client.get(CONTRACTS, params=params, headers=auth).json()) == ["NS-CON-1004"]
    params = {"contract_status": "NEW", "bucket": "0_30"}
    assert _ids(client.get(CONTRACTS, params=params, headers=auth).json()) == []


def test_invalid_contract_status_filter_is_rejected(client: TestClient, auth: dict[str, str]) -> None:
    assert client.get(CONTRACTS, params={"contract_status": "DONE"}, headers=auth).status_code == 422


def test_change_status_updates_contract_and_writes_audit(
    client: TestClient, auth: dict[str, str], session: Session
) -> None:
    pk = _pk(session, "NS-CON-1002")

    response = client.patch(_status_url(pk), json={"status": "IN_PROGRESS"}, headers=auth)

    assert response.status_code == 200
    assert response.json()["status"] == "IN_PROGRESS"
    assert client.get(f"{CONTRACTS}/{pk}", headers=auth).json()["status"] == "IN_PROGRESS"
    audits = session.scalars(select(AuditLog).where(AuditLog.contract_db_id == pk)).all()
    assert len(audits) == 1
    assert audits[0].event_type == STATUS_CHANGED_EVENT
    assert audits[0].details == {"from": "NEW", "to": "IN_PROGRESS"}
    assert audits[0].actor.startswith("user:")

    assert client.patch(_status_url(pk), json={"status": "ACTIVE"}, headers=auth).json()["status"] == "ACTIVE"


def test_setting_same_status_writes_no_audit(client: TestClient, auth: dict[str, str], session: Session) -> None:
    pk = _pk(session, "NS-CON-1001")
    response = client.patch(_status_url(pk), json={"status": "ACTIVE"}, headers=auth)
    assert response.status_code == 200
    assert session.scalars(select(AuditLog).where(AuditLog.contract_db_id == pk)).all() == []


@pytest.mark.parametrize("payload", [{"status": "DONE"}, {}])
def test_change_status_rejects_invalid_values(
    client: TestClient, auth: dict[str, str], session: Session, payload: dict[str, str]
) -> None:
    pk = _pk(session, "NS-CON-1002")
    assert client.patch(_status_url(pk), json=payload, headers=auth).status_code == 422


def test_expired_cannot_be_set_before_end_date(client: TestClient, auth: dict[str, str], session: Session) -> None:
    pk = _pk(session, "NS-CON-1002")  # ends +400d
    response = client.patch(_status_url(pk), json={"status": "EXPIRED"}, headers=auth)
    assert response.status_code == 422
    assert "end date" in response.json()["detail"]


def test_expired_contract_status_can_be_changed_and_overrides_expired(
    client: TestClient, auth: dict[str, str], session: Session
) -> None:
    pk = _pk(session, "NS-CON-1008")  # ended -20d, stored ACTIVE, shown EXPIRED

    response = client.patch(_status_url(pk), json={"status": "ACTIVE"}, headers=auth)

    assert response.status_code == 200
    assert response.json()["status"] == "ACTIVE"
    audit = session.scalars(select(AuditLog).where(AuditLog.contract_db_id == pk)).one()
    assert audit.details == {"from": "EXPIRED", "to": "ACTIVE"}
    # The list filters agree with the shown status.
    assert "NS-CON-1008" in _ids(client.get(CONTRACTS, params={"contract_status": "ACTIVE"}, headers=auth).json())
    assert _ids(client.get(CONTRACTS, params={"contract_status": "EXPIRED"}, headers=auth).json()) == []


def test_setting_expired_restores_automatic_status(
    client: TestClient, auth: dict[str, str], session: Session
) -> None:
    pk = _pk(session, "NS-CON-1008")
    assert client.patch(_status_url(pk), json={"status": "TERMINATED"}, headers=auth).json()["status"] == "TERMINATED"

    response = client.patch(_status_url(pk), json={"status": "EXPIRED"}, headers=auth)

    assert response.status_code == 200
    assert response.json()["status"] == "EXPIRED"
    assert _ids(client.get(CONTRACTS, params={"contract_status": "EXPIRED"}, headers=auth).json()) == ["NS-CON-1008"]
    assert _ids(client.get(CONTRACTS, params={"contract_status": "TERMINATED"}, headers=auth).json()) == []


def test_terminate_contract(client: TestClient, auth: dict[str, str], session: Session) -> None:
    pk = _pk(session, "NS-CON-1001")

    response = client.patch(_status_url(pk), json={"status": "TERMINATED"}, headers=auth)

    assert response.status_code == 200
    assert response.json()["status"] == "TERMINATED"
    audit = session.scalars(select(AuditLog).where(AuditLog.contract_db_id == pk)).one()
    assert audit.details == {"from": "ACTIVE", "to": "TERMINATED"}
    body = client.get(CONTRACTS, params={"contract_status": "TERMINATED"}, headers=auth).json()
    assert _ids(body) == ["NS-CON-1001"]
    active = client.get(CONTRACTS, params={"contract_status": "ACTIVE"}, headers=auth).json()
    assert "NS-CON-1001" not in _ids(active)


def test_terminated_contract_past_end_date_stays_terminated(
    client: TestClient, auth: dict[str, str], session: Session
) -> None:
    contract = session.scalar(select(Contract).where(Contract.contract_id == "NS-CON-1008"))  # ended -20d
    assert contract is not None
    contract.lifecycle_status = LifecycleStatus.TERMINATED
    session.flush()

    items = {i["contract_id"]: i["status"] for i in client.get(CONTRACTS, headers=auth).json()["items"]}
    assert items["NS-CON-1008"] == "TERMINATED"
    expired = client.get(CONTRACTS, params={"contract_status": "EXPIRED"}, headers=auth).json()
    assert _ids(expired) == []
    terminated = client.get(CONTRACTS, params={"contract_status": "TERMINATED"}, headers=auth).json()
    assert _ids(terminated) == ["NS-CON-1008"]


def test_change_status_not_found(client: TestClient, auth: dict[str, str]) -> None:
    response = client.patch(_status_url(999999), json={"status": "ACTIVE"}, headers=auth)
    assert response.status_code == 404


def test_change_status_requires_authentication(client: TestClient, session: Session) -> None:
    pk = _pk(session, "NS-CON-1002")
    assert client.patch(_status_url(pk), json={"status": "ACTIVE"}).status_code == 401


def test_new_contract_starts_as_new(client: TestClient, auth: dict[str, str], session: Session) -> None:
    supplier = session.scalar(select(Supplier).where(Supplier.name == "Harbourline Logistics"))
    assert supplier is not None
    payload = {
        "title": "Freight pilot",
        "category": "Logistics",
        "supplier_id": supplier.id,
        "start_date": "2027-04-01",
        "end_date": "2028-04-01",
        "currency": "EUR",
        "notice_period_days": 30,
    }
    response = client.post(CONTRACTS, json=payload, headers=auth)
    assert response.status_code == 201
    assert response.json()["status"] == "NEW"


# --- Expiry tabs, summary and terminated contracts ------------------------------

SUMMARY = "/api/v1/contracts/expiry-summary"


def _set_stored(session: Session, contract_id: str, status: LifecycleStatus, changed_on=None) -> None:
    contract = session.scalar(select(Contract).where(Contract.contract_id == contract_id))
    assert contract is not None
    contract.lifecycle_status = status
    contract.status_changed_on = changed_on
    session.flush()


def test_terminated_contract_leaves_expiry_tabs_summary_and_bucket(
    client: TestClient, auth: dict[str, str], session: Session
) -> None:
    _set_stored(session, "NS-CON-1004", LifecycleStatus.TERMINATED)  # ends +12d (0-30 bucket)
    _set_stored(session, "NS-CON-1001", LifecycleStatus.TERMINATED)  # ends +240d (over 90)

    assert "NS-CON-1004" not in _ids(client.get(CONTRACTS, params={"bucket": "0_30"}, headers=auth).json())
    assert "NS-CON-1001" not in _ids(client.get(CONTRACTS, params={"status": "ACTIVE"}, headers=auth).json())
    item = next(i for i in client.get(CONTRACTS, headers=auth).json()["items"] if i["contract_id"] == "NS-CON-1004")
    assert item["expiry_bucket"] is None
    summary = client.get(SUMMARY, headers=auth).json()
    assert summary["expiring_0_30"] == 0
    assert summary["active"] == 3
    assert summary["total"] == 10


def test_expired_tab_matches_expired_status(client: TestClient, auth: dict[str, str], session: Session) -> None:
    from tests.conftest import API_TODAY

    # 1008 ended -20d. A user set it Active after the end date, so it no longer shows as Expired.
    _set_stored(session, "NS-CON-1008", LifecycleStatus.ACTIVE, changed_on=API_TODAY)
    assert _ids(client.get(CONTRACTS, params={"status": "EXPIRED"}, headers=auth).json()) == []
    assert client.get(SUMMARY, headers=auth).json()["expired"] == 0

    _set_stored(session, "NS-CON-1008", LifecycleStatus.ACTIVE, changed_on=None)
    assert _ids(client.get(CONTRACTS, params={"status": "EXPIRED"}, headers=auth).json()) == ["NS-CON-1008"]
    assert client.get(SUMMARY, headers=auth).json()["expired"] == 1


@pytest.mark.parametrize(
    "params",
    [
        {"status": "EXPIRED", "contract_status": "ACTIVE"},
        {"bucket": "0_30", "contract_status": "TERMINATED"},
    ],
)
def test_contradictory_filters_return_nothing(
    client: TestClient, auth: dict[str, str], params: dict[str, str]
) -> None:
    body = client.get(CONTRACTS, params=params, headers=auth).json()
    assert body["items"] == []
    assert body["total"] == 0


def test_detail_lists_allowed_statuses(client: TestClient, auth: dict[str, str], session: Session) -> None:
    running = client.get(f"{CONTRACTS}/{_pk(session, 'NS-CON-1001')}", headers=auth).json()
    assert running["allowed_statuses"] == ["NEW", "IN_PROGRESS", "ACTIVE", "TERMINATED"]
    ended = client.get(f"{CONTRACTS}/{_pk(session, 'NS-CON-1008')}", headers=auth).json()
    assert ended["allowed_statuses"] == ["NEW", "IN_PROGRESS", "ACTIVE", "TERMINATED", "EXPIRED"]


# --- Create validation -----------------------------------------------------------


def _create_payload(session: Session, **overrides: object) -> dict[str, object]:
    supplier = session.scalar(select(Supplier).where(Supplier.name == "Harbourline Logistics"))
    assert supplier is not None
    payload: dict[str, object] = {
        "title": "Validation check",
        "category": "Logistics",
        "supplier_id": supplier.id,
        "start_date": "2027-04-01",
        "end_date": "2028-04-01",
        "currency": "EUR",
        "notice_period_days": 30,
    }
    payload.update(overrides)
    return payload


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"supplier_id": 999999}, "Supplier not found"),
        ({"procurement_owner_id": 999999}, "Procurement owner not found"),
        ({"business_owner_id": 999999}, "Business owner not found"),
    ],
)
def test_create_rejects_unknown_references(
    client: TestClient, auth: dict[str, str], session: Session, overrides: dict[str, object], message: str
) -> None:
    response = client.post(CONTRACTS, json=_create_payload(session, **overrides), headers=auth)
    assert response.status_code == 422
    assert response.json()["detail"] == message


def test_create_rejects_business_owner_with_wrong_role(
    client: TestClient, auth: dict[str, str], session: Session
) -> None:
    from app.models import User, UserRole

    procurement_user = session.scalar(select(User).where(User.role == UserRole.PROCUREMENT_USER))
    assert procurement_user is not None
    response = client.post(
        CONTRACTS, json=_create_payload(session, business_owner_id=procurement_user.id), headers=auth
    )
    assert response.status_code == 422
    assert response.json()["detail"] == "Business owner must be a business owner"


@pytest.mark.parametrize(
    "overrides",
    [
        {"end_date": "2027-03-31"},  # before start_date
        {"title": "   "},
        {"category": ""},
        {"currency": "gbp"},
        {"notice_period_days": -1},
        {"contract_value": "-5"},
    ],
)
def test_create_rejects_invalid_fields(
    client: TestClient, auth: dict[str, str], session: Session, overrides: dict[str, object]
) -> None:
    assert client.post(CONTRACTS, json=_create_payload(session, **overrides), headers=auth).status_code == 422
