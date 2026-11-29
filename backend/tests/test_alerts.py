"""Tests for 90-day alert eligibility and recipient resolution."""

from datetime import date, timedelta

import pytest
from sqlalchemy.orm import Session

from app.models import AlertLog, AlertStatus, AlertType, Contract, RenewalType, Supplier, User, UserRole
from app.services.alerts import (
    find_90_day_alert_candidates,
    is_eligible_for_90_day_alert,
    resolve_alert_recipient,
)

TODAY = date(2027, 3, 15)
SHARED_MAILBOX = "procurement-shared@northstar.example"


def end_in(days: int) -> date:
    return TODAY + timedelta(days=days)


# --- Pure rule -------------------------------------------------------------


@pytest.mark.parametrize(
    ("days", "eligible"),
    [(91, False), (90, True), (61, True), (30, True), (0, True), (-1, False), (-30, False)],
)
def test_eligibility_window(days: int, eligible: bool) -> None:
    assert is_eligible_for_90_day_alert(end_in(days), TODAY, already_sent=False) is eligible


def test_exactly_90_days_is_eligible() -> None:
    assert is_eligible_for_90_day_alert(end_in(90), TODAY, already_sent=False)


def test_91_days_is_not_eligible() -> None:
    assert not is_eligible_for_90_day_alert(end_in(91), TODAY, already_sent=False)


def test_expired_contract_is_not_eligible() -> None:
    assert not is_eligible_for_90_day_alert(end_in(-1), TODAY, already_sent=False)


def test_already_sent_alert_prevents_eligibility() -> None:
    assert not is_eligible_for_90_day_alert(end_in(45), TODAY, already_sent=True)


def test_recipient_is_procurement_owner() -> None:
    owner = User(email="priya.raman@northstar.example", full_name="Priya", role=UserRole.PROCUREMENT_USER)
    recipient = resolve_alert_recipient(owner, SHARED_MAILBOX)
    assert recipient.email == "priya.raman@northstar.example"
    assert recipient.used_fallback is False


def test_missing_procurement_owner_falls_back_to_shared_mailbox() -> None:
    recipient = resolve_alert_recipient(None, SHARED_MAILBOX)
    assert recipient.email == SHARED_MAILBOX
    assert recipient.used_fallback is True


# --- Database query (rolled back after each test) ---------------------------


def _make_contract(
    session: Session, contract_id: str, days: int, supplier: Supplier, owner: User | None
) -> Contract:
    end_date = end_in(days)
    contract = Contract(
        contract_id=contract_id,
        title=f"Test {contract_id}",
        category="Test",
        supplier=supplier,
        procurement_owner=owner,
        start_date=end_date - timedelta(days=365),
        end_date=end_date,
        currency="GBP",
        renewal_type=RenewalType.MANUAL_RENEWAL,
        notice_period_days=30,
    )
    session.add(contract)
    return contract


def test_terminated_contracts_get_no_alert(session: Session) -> None:
    from app.models import LifecycleStatus
    from app.services.alerts import find_90_day_alert_candidates

    supplier = Supplier(name="TEST Terminated Supplier")
    session.add(supplier)
    running = _make_contract(session, "TEST-RUNNING", 45, supplier, None)
    terminated = _make_contract(session, "TEST-TERMINATED", 45, supplier, None)
    terminated.lifecycle_status = LifecycleStatus.TERMINATED
    session.flush()

    ids = {c.contract.contract_id for c in find_90_day_alert_candidates(session, TODAY, "shared@northstar.example")}
    assert running.contract_id in ids
    assert terminated.contract_id not in ids


def test_find_candidates(session: Session) -> None:
    supplier = Supplier(name="TEST Alert Supplier")
    owner = User(email="test.owner@northstar.example", full_name="Test Owner", role=UserRole.PROCUREMENT_USER)
    session.add_all([supplier, owner])

    _make_contract(session, "TEST-90", 90, supplier, owner)
    _make_contract(session, "TEST-91", 91, supplier, owner)
    _make_contract(session, "TEST-0", 0, supplier, owner)
    _make_contract(session, "TEST-EXPIRED", -1, supplier, owner)
    _make_contract(session, "TEST-NO-OWNER", 45, supplier, None)
    sent = _make_contract(session, "TEST-SENT", 30, supplier, owner)
    failed = _make_contract(session, "TEST-FAILED", 20, supplier, owner)
    session.flush()

    session.add_all(
        [
            AlertLog(contract_db_id=sent.id, alert_type=AlertType.EXPIRY_90_DAY,
                     status=AlertStatus.SENT, recipient_email=owner.email, used_fallback=False),
            AlertLog(contract_db_id=failed.id, alert_type=AlertType.EXPIRY_90_DAY,
                     status=AlertStatus.FAILED, recipient_email=owner.email, used_fallback=False),
        ]
    )
    session.flush()

    candidates = {
        c.contract.contract_id: c
        for c in find_90_day_alert_candidates(session, TODAY, SHARED_MAILBOX)
        if c.contract.contract_id.startswith("TEST-")
    }

    # Within window, not yet successfully sent. FAILED is retryable, SENT is not.
    assert set(candidates) == {"TEST-90", "TEST-0", "TEST-NO-OWNER", "TEST-FAILED"}

    assert candidates["TEST-90"].days_until_expiry == 90
    assert candidates["TEST-90"].recipient.email == owner.email
    assert candidates["TEST-90"].recipient.used_fallback is False

    assert candidates["TEST-NO-OWNER"].recipient.email == SHARED_MAILBOX
    assert candidates["TEST-NO-OWNER"].recipient.used_fallback is True
