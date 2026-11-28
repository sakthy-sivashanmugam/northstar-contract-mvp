"""Verify the seed data.

Requires the PostgreSQL database configured in backend/.env. Each test runs
inside a transaction that is rolled back, so the database is left unchanged.
"""

from collections.abc import Iterator
from datetime import date

import pytest
from sqlalchemy import func, select
from sqlalchemy.orm import Session

from app.db.base import Base
from app.db.seed import CONTRACTS, SUPPLIERS, USERS, seed
from app.db.session import engine
from app.models import AlertLog, Contract, Supplier, User, UserRole

TODAY = date(2027, 3, 15)  # fixed so the test never depends on the real date

SEED_EMAILS = [u.email for u in USERS]
SEED_CONTRACT_IDS = [c.contract_id for c in CONTRACTS]


@pytest.fixture
def session() -> Iterator[Session]:
    Base.metadata.create_all(engine)
    with engine.connect() as conn:
        trans = conn.begin()
        sess = Session(bind=conn, join_transaction_mode="create_savepoint")
        try:
            yield sess
        finally:
            sess.close()
            trans.rollback()


def _counts(session: Session) -> tuple[int, int, int, int]:
    return (
        session.scalar(select(func.count()).select_from(User)) or 0,
        session.scalar(select(func.count()).select_from(Supplier)) or 0,
        session.scalar(select(func.count()).select_from(Contract)) or 0,
        session.scalar(select(func.count()).select_from(AlertLog)) or 0,
    )


def _contracts(session: Session) -> dict[str, Contract]:
    rows = session.scalars(select(Contract).where(Contract.contract_id.in_(SEED_CONTRACT_IDS)))
    return {c.contract_id: c for c in rows}


def test_seed_creates_expected_rows(session: Session) -> None:
    seed(session, TODAY)

    assert session.scalar(select(func.count()).where(User.email.in_(SEED_EMAILS))) == len(USERS)
    assert session.scalar(select(func.count()).where(Supplier.name.in_(SUPPLIERS))) == len(SUPPLIERS)
    assert len(_contracts(session)) == len(CONTRACTS)

    roles = set(session.scalars(select(User.role).where(User.email.in_(SEED_EMAILS))))
    assert roles == {UserRole.PROCUREMENT_USER, UserRole.BUSINESS_OWNER}


def test_seed_covers_required_scenarios(session: Session) -> None:
    seed(session, TODAY)
    contracts = _contracts(session)
    days_left = {cid: (c.end_date - TODAY).days for cid, c in contracts.items()}

    assert any(d > 90 for d in days_left.values()), "active > 90 days"
    assert any(0 <= d <= 30 for d in days_left.values()), "expiring 0-30"
    assert any(31 <= d <= 60 for d in days_left.values()), "expiring 31-60"
    assert any(61 <= d <= 90 for d in days_left.values()), "expiring 61-90"
    assert 90 in days_left.values(), "exactly 90 days"
    assert any(d < 0 for d in days_left.values()), "expired"
    assert any(c.procurement_owner_id is None for c in contracts.values()), "missing procurement owner"
    assert any(c.notice_period_days > 90 for c in contracts.values()), "notice period > 90"
    assert all(c.end_date >= c.start_date for c in contracts.values())


def test_seed_is_idempotent(session: Session) -> None:
    seed(session, TODAY)
    after_first = _counts(session)

    seed(session, TODAY)
    assert _counts(session) == after_first

    # A later run re-anchors dates to the new "today" without duplicating rows.
    later = date(2027, 6, 1)
    seed(session, later)
    assert _counts(session) == after_first
    c = _contracts(session)["NS-CON-1007"]
    assert (c.end_date - later).days == 90


def test_seed_creates_no_alert_logs(session: Session) -> None:
    before = _counts(session)[3]
    seed(session, TODAY)
    seed(session, TODAY)
    assert _counts(session)[3] == before
