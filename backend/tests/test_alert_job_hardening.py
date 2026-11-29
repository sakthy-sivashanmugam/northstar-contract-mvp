"""Regression tests for Stage 5.1 hardening: row locking, stale candidates,
per-contract commits, narrow conflict handling and the sandbox path setting."""

from collections.abc import Iterator
from datetime import UTC, date, datetime, timedelta
from pathlib import Path
from uuid import uuid4

import pytest
from sqlalchemy import delete, select, text, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import BACKEND_DIR, Settings
from app.models import AlertLog, AlertStatus, AlertType, AuditLog, Contract, RenewalType, Supplier, User, UserRole
from app.notifications.email import CapturedEmail, EmailMessage, InMemoryEmailSandbox
from app.repositories import alerts as alert_repo
from app.services.alert_job import AlertOutcome, process_90_day_alerts, process_alert_candidate
from app.services.alerts import AlertCandidate, find_90_day_alert_candidates, resolve_alert_recipient
from app.services.expiry import days_until_expiry

TODAY = date(2027, 3, 15)
NOW = datetime(2027, 3, 15, 7, 0, tzinfo=UTC)
SHARED_MAILBOX = "procurement-shared@northstar.example"


def _contract(contract_id: str, days: int, supplier: Supplier, owner: User | None) -> Contract:
    end_date = TODAY + timedelta(days=days)
    return Contract(
        contract_id=contract_id,
        title=f"Hardening {contract_id}",
        category="Facilities",
        supplier=supplier,
        procurement_owner=owner,
        start_date=end_date - timedelta(days=365),
        end_date=end_date,
        currency="GBP",
        renewal_type=RenewalType.MANUAL_RENEWAL,
        notice_period_days=30,
    )


def _candidate(contract: Contract) -> AlertCandidate:
    return AlertCandidate(
        contract=contract,
        recipient=resolve_alert_recipient(contract.procurement_owner, SHARED_MAILBOX),
        days_until_expiry=days_until_expiry(contract.end_date, TODAY),
    )


# --- Single-session tests (rolled back) --------------------------------------


@pytest.fixture
def db(session: Session) -> Iterator[Session]:
    for model in (AuditLog, AlertLog, Contract, Supplier, User):
        session.execute(delete(model))
    yield session


@pytest.fixture
def contract(db: Session) -> Contract:
    supplier = Supplier(name="Hardening Supplier")
    owner = User(email="hardening.owner@northstar.example", full_name="Hardening Owner",
                 role=UserRole.PROCUREMENT_USER)
    c = _contract("TEST-H1", 40, supplier, owner)
    db.add_all([supplier, owner, c])
    db.flush()
    return c


def _add_alert(db: Session, contract: Contract, status: AlertStatus) -> AlertLog:
    alert = AlertLog(contract_db_id=contract.id, alert_type=AlertType.EXPIRY_90_DAY, status=status,
                     recipient_email="old@northstar.example", used_fallback=False)
    db.add(alert)
    db.flush()
    return alert


def test_stale_candidate_list_does_not_resend(db: Session, contract: Contract) -> None:
    """Another run sends and commits the alert after this run built its candidate list."""
    sandbox = InMemoryEmailSandbox()
    calls = 0

    def commit() -> None:
        nonlocal calls
        calls += 1
        if calls == 1:  # runs right after the candidate list is read
            _add_alert(db, contract, AlertStatus.SENT)
        db.commit()

    result = process_90_day_alerts(db, sandbox, TODAY, NOW, SHARED_MAILBOX, commit=commit)

    assert result.skipped == ["TEST-H1"] and result.sent == [] and result.failed == []
    assert sandbox.outbox == []
    assert db.scalars(select(AuditLog)).all() == []


def test_lock_reads_current_status_not_stale_session_copy(db: Session, contract: Contract) -> None:
    alert = _add_alert(db, contract, AlertStatus.FAILED)  # session now holds a FAILED copy
    db.execute(update(AlertLog).where(AlertLog.id == alert.id).values(status=AlertStatus.SENT)
               .execution_options(synchronize_session=False))
    sandbox = InMemoryEmailSandbox()

    outcome = process_alert_candidate(db, sandbox, _candidate(contract), TODAY, NOW)

    assert outcome is AlertOutcome.SKIPPED_ALREADY_SENT
    assert sandbox.outbox == []


def test_unique_conflict_with_concurrent_insert_is_skipped(
    db: Session, contract: Contract, monkeypatch: pytest.MonkeyPatch
) -> None:
    """Simulates another run inserting the alert row between our check and our insert."""
    _add_alert(db, contract, AlertStatus.SENT)
    monkeypatch.setattr(alert_repo, "lock_alert", lambda *a: None)
    monkeypatch.setattr(alert_repo, "alert_exists", lambda *a: False)
    sandbox = InMemoryEmailSandbox()

    outcome = process_alert_candidate(db, sandbox, _candidate(contract), TODAY, NOW)

    assert outcome is AlertOutcome.SKIPPED_CONFLICT
    assert sandbox.outbox == []
    assert len(db.scalars(select(AlertLog)).all()) == 1  # session still usable after the conflict


def test_other_integrity_error_is_raised_not_skipped(
    db: Session, contract: Contract, monkeypatch: pytest.MonkeyPatch
) -> None:
    """A foreign-key violation must surface; earlier contracts stay committed."""
    supplier, owner = contract.supplier, contract.procurement_owner
    second = _contract("TEST-H2", 60, supplier, owner)  # processed after TEST-H1 (later end date)
    db.add(second)
    db.flush()

    real_add_alert = alert_repo.add_alert

    def broken_add_alert(session: Session, alert: AlertLog) -> AlertLog:
        if alert.contract_db_id == second.id:
            alert.contract_db_id = 2_000_000_000  # no such contract
        return real_add_alert(session, alert)

    monkeypatch.setattr(alert_repo, "add_alert", broken_add_alert)
    commits: list[int] = []

    def commit() -> None:
        commits.append(1)
        db.commit()

    with pytest.raises(IntegrityError):
        process_90_day_alerts(db, InMemoryEmailSandbox(), TODAY, NOW, SHARED_MAILBOX, commit=commit)

    assert len(commits) == 2  # after the candidate read, then after TEST-H1; never after the failure
    db.rollback()
    statuses = {a.contract_db_id: a.status for a in db.scalars(select(AlertLog))}
    assert statuses == {contract.id: AlertStatus.SENT}


def test_commit_called_after_each_contract(db: Session, contract: Contract) -> None:
    supplier, owner = contract.supplier, contract.procurement_owner
    db.add_all([_contract("TEST-H2", 20, supplier, None), _contract("TEST-H3", 91, supplier, owner)])
    db.flush()
    commits: list[int] = []

    def commit() -> None:
        commits.append(len(db.scalars(select(AlertLog)).all()))
        db.commit()

    result = process_90_day_alerts(db, InMemoryEmailSandbox(), TODAY, NOW, SHARED_MAILBOX, commit=commit)

    assert sorted(result.sent) == ["TEST-H1", "TEST-H2"]
    assert commits == [0, 1, 2]  # read, then one commit per eligible contract (91 days is not eligible)


# --- Two real transactions (committed rows, removed afterwards) -------------


@pytest.fixture
def committed_failed_alert() -> Iterator[int]:
    """A committed contract with a FAILED alert, visible to separate connections. Yields contract.id."""
    from app.db.init_db import init_db
    from app.db.session import engine

    init_db(engine)
    tag = uuid4().hex[:10]
    with Session(engine) as s:
        supplier = Supplier(name=f"TEST-CONC {tag}")
        owner = User(email=f"conc.{tag}@northstar.example", full_name="Concurrency Owner",
                     role=UserRole.PROCUREMENT_USER)
        c = _contract(f"TEST-CONC-{tag}", 30, supplier, owner)
        s.add_all([supplier, owner, c])
        s.flush()
        s.add(AlertLog(contract_db_id=c.id, alert_type=AlertType.EXPIRY_90_DAY, status=AlertStatus.FAILED,
                       recipient_email=owner.email, used_fallback=False, error_message="earlier failure"))
        s.commit()
        ids = (c.id, supplier.id, owner.id)
    try:
        yield ids[0]
    finally:
        with Session(engine) as s:
            s.execute(delete(AuditLog).where(AuditLog.contract_db_id == ids[0]))
            s.execute(delete(AlertLog).where(AlertLog.contract_db_id == ids[0]))
            s.execute(delete(Contract).where(Contract.id == ids[0]))
            s.execute(delete(Supplier).where(Supplier.id == ids[1]))
            s.execute(delete(User).where(User.id == ids[2]))
            s.commit()


def _open_session() -> Session:
    from app.db.session import engine

    s = Session(engine)
    # Fail fast instead of hanging if a lock were ever waited on.
    s.execute(text("SET LOCAL lock_timeout = '2s'"))
    return s


def test_locked_alert_is_skipped_without_waiting(committed_failed_alert: int) -> None:
    with _open_session() as holder, _open_session() as other:
        assert alert_repo.lock_alert(holder, committed_failed_alert, AlertType.EXPIRY_90_DAY) is not None
        contract = other.get(Contract, committed_failed_alert)
        assert contract is not None
        sandbox = InMemoryEmailSandbox()

        outcome = process_alert_candidate(other, sandbox, _candidate(contract), TODAY, NOW)

        assert outcome is AlertOutcome.SKIPPED_LOCKED
        assert sandbox.outbox == []
        holder.rollback()
        other.rollback()


def test_two_concurrent_retries_send_one_email(committed_failed_alert: int) -> None:
    """Run B starts while run A is mid-send on the same FAILED alert."""
    with _open_session() as session_a, _open_session() as session_b:
        contract_a = session_a.get(Contract, committed_failed_alert)
        contract_b = session_b.get(Contract, committed_failed_alert)
        assert contract_a is not None and contract_b is not None
        sandbox_b = InMemoryEmailSandbox()
        outcome_b: list[AlertOutcome] = []

        class SandboxA(InMemoryEmailSandbox):
            def send(self, message: EmailMessage, now: datetime) -> CapturedEmail:
                outcome_b.append(process_alert_candidate(session_b, sandbox_b, _candidate(contract_b), TODAY, now))
                return super().send(message, now)

        sandbox_a = SandboxA()
        outcome_a = process_alert_candidate(session_a, sandbox_a, _candidate(contract_a), TODAY, NOW)
        session_a.commit()
        session_b.rollback()

        assert outcome_a is AlertOutcome.SENT
        assert outcome_b == [AlertOutcome.SKIPPED_LOCKED]
        assert len(sandbox_a.outbox) == 1 and sandbox_b.outbox == []

        # B retries later from its stale candidate: the lock is free, but the alert is now SENT.
        s = _open_session()
        try:
            again = process_alert_candidate(s, sandbox_b, _candidate(contract_b), TODAY, NOW)
            assert again is AlertOutcome.SKIPPED_ALREADY_SENT
            assert sandbox_b.outbox == []
            rows = s.scalars(select(AlertLog).where(AlertLog.contract_db_id == committed_failed_alert)).all()
            assert [(r.status, r.error_message) for r in rows] == [(AlertStatus.SENT, None)]
        finally:
            s.rollback()
            s.close()


def test_committed_candidates_exclude_sent_alert(committed_failed_alert: int) -> None:
    """After a committed SENT, a fresh run does not even list the contract."""
    with _open_session() as s:
        s.execute(update(AlertLog).where(AlertLog.contract_db_id == committed_failed_alert)
                  .values(status=AlertStatus.SENT))
        ids = {c.contract.id for c in find_90_day_alert_candidates(s, TODAY, SHARED_MAILBOX)}
        assert committed_failed_alert not in ids
        s.rollback()


# --- Sandbox path setting ----------------------------------------------------

_DB = {"postgres_db": "x", "postgres_user": "x", "postgres_password": "x"}


def test_relative_sandbox_dir_resolves_against_backend() -> None:
    settings = Settings(**_DB, email_sandbox_dir=Path("email_sandbox"), _env_file=None)  # type: ignore[call-arg]
    assert settings.email_sandbox_dir == BACKEND_DIR / "email_sandbox"
    assert (BACKEND_DIR / "app" / "core" / "config.py").is_file()


def test_default_sandbox_dir_is_inside_backend() -> None:
    settings = Settings(**_DB, _env_file=None)  # type: ignore[call-arg]
    assert settings.email_sandbox_dir == BACKEND_DIR / "email_sandbox"


def test_absolute_sandbox_dir_is_kept(tmp_path: Path) -> None:
    settings = Settings(**_DB, email_sandbox_dir=tmp_path, _env_file=None)  # type: ignore[call-arg]
    assert settings.email_sandbox_dir == tmp_path
