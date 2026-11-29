"""Tests for 90-day alert execution: lifecycle, fallback, retry, idempotency, email content, audit."""

import json
from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from typing import TYPE_CHECKING

import pytest
from sqlalchemy import delete, select
from sqlalchemy.orm import Session

from app.models import AlertLog, AlertStatus, AlertType, AuditLog, Contract, RenewalType, Supplier, User, UserRole
from app.notifications.email import (
    CapturedEmail,
    EmailDeliveryError,
    EmailMessage,
    FileEmailSandbox,
    InMemoryEmailSandbox,
)
from app.services.alert_job import (
    EVENT_ALERT_FAILED,
    EVENT_ALERT_SENT,
    AlertRunResult,
    process_90_day_alerts,
)

if TYPE_CHECKING:
    from fastapi.testclient import TestClient

TODAY = date(2027, 3, 15)
NOW = datetime(2027, 3, 15, 7, 0, tzinfo=UTC)
SHARED_MAILBOX = "procurement-shared@northstar.example"
OWNER_EMAIL = "test.owner@northstar.example"


class FailingSandbox:
    """A sender whose capture always fails."""

    def send(self, message: EmailMessage, now: datetime) -> CapturedEmail:
        raise EmailDeliveryError("Email sandbox unavailable")


@pytest.fixture
def db(session: Session) -> Iterator[Session]:
    """Empty dataset inside the rolled-back test transaction, so only test rows exist."""
    for model in (AuditLog, AlertLog, Contract, Supplier, User):
        session.execute(delete(model))
    yield session


@pytest.fixture
def supplier(db: Session) -> Supplier:
    s = Supplier(name="Acme Test Supplies")
    db.add(s)
    return s


@pytest.fixture
def owner(db: Session) -> User:
    u = User(email=OWNER_EMAIL, full_name="Test Owner", role=UserRole.PROCUREMENT_USER)
    db.add(u)
    return u


def make_contract(
    db: Session,
    supplier: Supplier,
    owner: User | None,
    days: int,
    contract_id: str = "TEST-001",
    notice_period_days: int = 30,
) -> Contract:
    end_date = TODAY + timedelta(days=days)
    c = Contract(
        contract_id=contract_id,
        title=f"Office cleaning {contract_id}",
        category="Facilities",
        supplier=supplier,
        procurement_owner=owner,
        start_date=end_date - timedelta(days=365),
        end_date=end_date,
        currency="GBP",
        renewal_type=RenewalType.MANUAL_RENEWAL,
        notice_period_days=notice_period_days,
    )
    db.add(c)
    db.flush()
    return c


def run(db: Session, sender: object | None = None, today: date = TODAY, now: datetime = NOW) -> AlertRunResult:
    # In the test session, commit() releases a savepoint; the outer test transaction is still rolled back.
    return process_90_day_alerts(
        db, sender or InMemoryEmailSandbox(), today=today, now=now,  # type: ignore[arg-type]
        shared_mailbox=SHARED_MAILBOX, commit=db.commit,
    )


def alerts_for(db: Session, contract: Contract) -> list[AlertLog]:
    return list(db.scalars(select(AlertLog).where(AlertLog.contract_db_id == contract.id)))


def audits_for(db: Session, contract: Contract) -> list[AuditLog]:
    return list(db.scalars(select(AuditLog).where(AuditLog.contract_db_id == contract.id).order_by(AuditLog.id)))


# --- Eligibility window ------------------------------------------------------


def test_eligible_contract_produces_sent_alert(db: Session, supplier: Supplier, owner: User) -> None:
    contract = make_contract(db, supplier, owner, days=45)
    sandbox = InMemoryEmailSandbox()

    result = run(db, sandbox)

    assert result.sent == ["TEST-001"] and result.failed == []
    [alert] = alerts_for(db, contract)
    assert alert.alert_type is AlertType.EXPIRY_90_DAY
    assert alert.status is AlertStatus.SENT
    assert alert.sent_at == NOW
    assert alert.recipient_email == OWNER_EMAIL
    assert alert.used_fallback is False
    assert alert.error_message is None
    [email] = sandbox.outbox
    assert email.recipient == OWNER_EMAIL
    assert email.captured_at == NOW


def test_exactly_90_days_produces_alert(db: Session, supplier: Supplier, owner: User) -> None:
    contract = make_contract(db, supplier, owner, days=90)
    assert run(db).sent == ["TEST-001"]
    assert [a.status for a in alerts_for(db, contract)] == [AlertStatus.SENT]


def test_contract_ending_today_produces_alert(db: Session, supplier: Supplier, owner: User) -> None:
    make_contract(db, supplier, owner, days=0)
    assert run(db).sent == ["TEST-001"]


def test_91_days_does_not_produce_alert(db: Session, supplier: Supplier, owner: User) -> None:
    contract = make_contract(db, supplier, owner, days=91)
    sandbox = InMemoryEmailSandbox()

    assert run(db, sandbox) == AlertRunResult()
    assert alerts_for(db, contract) == []
    assert sandbox.outbox == []


def test_expired_contract_does_not_produce_alert(db: Session, supplier: Supplier, owner: User) -> None:
    contract = make_contract(db, supplier, owner, days=-1)
    sandbox = InMemoryEmailSandbox()

    assert run(db, sandbox) == AlertRunResult()
    assert alerts_for(db, contract) == []
    assert sandbox.outbox == []


def test_catch_up_after_missed_runs(db: Session, supplier: Supplier, owner: User) -> None:
    """The job last ran when the contract was 95 days out, then missed its 90-day point."""
    contract = make_contract(db, supplier, owner, days=95)
    assert run(db, today=TODAY).sent == []

    later = TODAY + timedelta(days=40)  # 55 days left: well past the 90-day point
    later_now = NOW + timedelta(days=40)
    result = run(db, today=later, now=later_now)

    assert result.sent == ["TEST-001"]
    [alert] = alerts_for(db, contract)
    assert alert.status is AlertStatus.SENT
    assert alert.sent_at == later_now


def test_long_notice_period_does_not_prevent_alert(db: Session, supplier: Supplier, owner: User) -> None:
    make_contract(db, supplier, owner, days=60, notice_period_days=120)
    assert run(db).sent == ["TEST-001"]


# --- Recipient ---------------------------------------------------------------


def test_missing_procurement_owner_uses_shared_mailbox(db: Session, supplier: Supplier) -> None:
    contract = make_contract(db, supplier, None, days=30)
    sandbox = InMemoryEmailSandbox()

    run(db, sandbox)

    [alert] = alerts_for(db, contract)
    assert alert.status is AlertStatus.SENT
    assert alert.recipient_email == SHARED_MAILBOX
    assert alert.used_fallback is True
    assert [e.recipient for e in sandbox.outbox] == [SHARED_MAILBOX]
    [audit] = audits_for(db, contract)
    assert audit.details is not None and audit.details["used_fallback"] is True
    assert audit.details["recipient_email"] == SHARED_MAILBOX


# --- Alert once, retry, idempotency ------------------------------------------


def test_existing_sent_alert_is_not_repeated(db: Session, supplier: Supplier, owner: User) -> None:
    contract = make_contract(db, supplier, owner, days=20)
    earlier = NOW - timedelta(days=50)
    db.add(
        AlertLog(contract_db_id=contract.id, alert_type=AlertType.EXPIRY_90_DAY, status=AlertStatus.SENT,
                 recipient_email=OWNER_EMAIL, used_fallback=False, sent_at=earlier)
    )
    db.flush()
    sandbox = InMemoryEmailSandbox()

    assert run(db, sandbox) == AlertRunResult()

    [alert] = alerts_for(db, contract)
    assert alert.sent_at == earlier
    assert sandbox.outbox == []
    assert audits_for(db, contract) == []


def test_failed_delivery_is_recorded_then_retried_on_same_row(
    db: Session, supplier: Supplier, owner: User
) -> None:
    contract = make_contract(db, supplier, owner, days=40)

    first = run(db, FailingSandbox())
    assert first.failed == ["TEST-001"] and first.sent == []
    [failed] = alerts_for(db, contract)
    assert failed.status is AlertStatus.FAILED
    assert failed.sent_at is None
    assert failed.error_message == "Email sandbox unavailable"

    sandbox = InMemoryEmailSandbox()
    retry_now = NOW + timedelta(days=1)
    second = run(db, sandbox, today=TODAY + timedelta(days=1), now=retry_now)

    assert second.sent == ["TEST-001"]
    [retried] = alerts_for(db, contract)
    assert retried.id == failed.id  # same logical alert, not a second row
    assert retried.status is AlertStatus.SENT
    assert retried.sent_at == retry_now
    assert retried.error_message is None
    assert len(sandbox.outbox) == 1
    assert [a.event_type for a in audits_for(db, contract)] == [EVENT_ALERT_FAILED, EVENT_ALERT_SENT]


def test_pending_alert_from_interrupted_run_is_retried(db: Session, supplier: Supplier, owner: User) -> None:
    contract = make_contract(db, supplier, owner, days=10)
    db.add(
        AlertLog(contract_db_id=contract.id, alert_type=AlertType.EXPIRY_90_DAY, status=AlertStatus.PENDING,
                 recipient_email=OWNER_EMAIL, used_fallback=False)
    )
    db.flush()

    assert run(db).sent == ["TEST-001"]
    [alert] = alerts_for(db, contract)
    assert alert.status is AlertStatus.SENT


def test_retry_uses_current_recipient(db: Session, supplier: Supplier, owner: User) -> None:
    """An owner assigned after a failed fallback attempt receives the retry."""
    contract = make_contract(db, supplier, None, days=40)
    run(db, FailingSandbox())
    contract.procurement_owner = owner
    db.flush()

    run(db)

    [alert] = alerts_for(db, contract)
    assert alert.recipient_email == OWNER_EMAIL
    assert alert.used_fallback is False


def test_repeated_processing_is_idempotent(db: Session, supplier: Supplier, owner: User) -> None:
    contract = make_contract(db, supplier, owner, days=70)
    sandbox = InMemoryEmailSandbox()

    assert run(db, sandbox).sent == ["TEST-001"]
    assert run(db, sandbox) == AlertRunResult()  # same day
    assert run(db, sandbox, today=TODAY + timedelta(days=5), now=NOW + timedelta(days=5)) == AlertRunResult()

    assert len(alerts_for(db, contract)) == 1
    assert len(sandbox.outbox) == 1
    assert len(audits_for(db, contract)) == 1


def test_one_failure_does_not_stop_other_contracts(db: Session, supplier: Supplier, owner: User) -> None:
    make_contract(db, supplier, owner, days=10, contract_id="TEST-A")
    make_contract(db, supplier, None, days=20, contract_id="TEST-B")

    class FailForSharedMailbox(InMemoryEmailSandbox):
        def send(self, message: EmailMessage, now: datetime) -> CapturedEmail:
            if message.recipient == SHARED_MAILBOX:
                raise EmailDeliveryError("Mailbox rejected")
            return super().send(message, now)

    result = run(db, FailForSharedMailbox())
    assert result.sent == ["TEST-A"]
    assert result.failed == ["TEST-B"]


# --- Audit -------------------------------------------------------------------


def test_audit_record_written_for_sent_alert(db: Session, supplier: Supplier, owner: User) -> None:
    contract = make_contract(db, supplier, owner, days=45)
    run(db)

    [alert] = alerts_for(db, contract)
    [audit] = audits_for(db, contract)
    assert audit.event_type == EVENT_ALERT_SENT
    assert audit.actor == "system:expiry-alert-job"
    assert audit.alert_log_id == alert.id
    assert audit.details == {
        "contract_id": "TEST-001",
        "alert_type": "EXPIRY_90_DAY",
        "recipient_email": OWNER_EMAIL,
        "used_fallback": False,
        "days_until_expiry": 45,
        "outcome": "SENT",
        "error_message": None,
        "attempted_at": NOW.isoformat(),
    }


# --- Email content -----------------------------------------------------------


def test_email_contains_contract_information(db: Session, supplier: Supplier, owner: User) -> None:
    make_contract(db, supplier, owner, days=45)
    sandbox = InMemoryEmailSandbox()
    run(db, sandbox)

    [email] = sandbox.outbox
    assert email.subject == "Contract TEST-001 expires in 45 days (29 Apr 2027)"
    for expected in (
        "TEST-001 - Office cleaning TEST-001",
        "Supplier:          Acme Test Supplies",
        "Category:          Facilities",
        "End date:          29 Apr 2027 (45 days from 15 Mar 2027)",
        "Notice period:     30 days",
        "Procurement owner: Test Owner",
        "No real email was delivered.",
    ):
        assert expected in email.body
    assert "Warning:" not in email.body


def test_email_for_fallback_and_long_notice_period(db: Session, supplier: Supplier) -> None:
    make_contract(db, supplier, None, days=0, notice_period_days=120)
    sandbox = InMemoryEmailSandbox()
    run(db, sandbox)

    [email] = sandbox.outbox
    assert email.subject == "Contract TEST-001 expires today (15 Mar 2027)"
    assert "Not assigned. This reminder was sent to the shared procurement mailbox." in email.body
    assert "Warning: Notice period of 120 days exceeds 90 days" in email.body


# --- File sandbox ------------------------------------------------------------


def test_file_sandbox_captures_message_as_json(tmp_path: Path) -> None:
    sandbox = FileEmailSandbox(tmp_path / "outbox")
    sandbox.send(EmailMessage("a@northstar.example", "Subject", "Body"), NOW)

    [path] = list((tmp_path / "outbox").glob("*.json"))
    assert json.loads(path.read_text(encoding="utf-8")) == {
        "recipient": "a@northstar.example",
        "subject": "Subject",
        "body": "Body",
        "captured_at": NOW.isoformat(),
    }


def test_file_sandbox_write_failure_raises_delivery_error(tmp_path: Path) -> None:
    blocker = tmp_path / "not-a-directory"
    blocker.write_text("x", encoding="utf-8")
    with pytest.raises(EmailDeliveryError):
        FileEmailSandbox(blocker).send(EmailMessage("a@northstar.example", "S", "B"), NOW)


# --- Integration with the read API ------------------------------------------


def test_job_output_appears_in_contract_alert_history(client: "TestClient", session: Session) -> None:
    """Run the job over the seed data, then read the alert back through the existing details endpoint."""
    from tests.conftest import API_TODAY, TEST_PASSWORD

    sandbox = InMemoryEmailSandbox()
    result = process_90_day_alerts(
        session, sandbox, today=API_TODAY, now=NOW, shared_mailbox=SHARED_MAILBOX, commit=session.commit
    )
    assert "NS-CON-1009" in result.sent  # seeded contract with no Procurement Owner, 61-90 bucket
    assert result.failed == []
    assert len(sandbox.outbox) == len(result.sent)

    token = client.post(
        "/api/v1/auth/login", json={"email": "priya.raman@northstar.example", "password": TEST_PASSWORD}
    ).json()["access_token"]
    pk = session.scalar(select(Contract.id).where(Contract.contract_id == "NS-CON-1009"))
    body = client.get(f"/api/v1/contracts/{pk}", headers={"Authorization": f"Bearer {token}"}).json()

    [alert] = body["alert_history"]
    assert alert["status"] == "SENT"
    assert alert["used_fallback"] is True
    assert alert["recipient_email"] == SHARED_MAILBOX
