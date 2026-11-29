from __future__ import annotations

import os
from collections.abc import Iterator
from datetime import date
from typing import TYPE_CHECKING

import pytest
from sqlalchemy.orm import Session

if TYPE_CHECKING:
    from fastapi.testclient import TestClient

# Test-only settings, applied before any app module reads configuration.
# setdefault: a value already exported in the environment wins.
os.environ.setdefault("JWT_SECRET_KEY", "test-only-jwt-secret-key-not-for-real-use-0123456789")
os.environ.setdefault("BCRYPT_ROUNDS", "4")  # fast hashing in tests
# Never let the API's background scheduler write alerts to the dev database during tests.
os.environ["ALERT_SCHEDULER_ENABLED"] = "false"

API_TODAY = date(2027, 3, 15)
TEST_PASSWORD = "Test-Password-123"


@pytest.fixture
def session() -> Iterator[Session]:
    """Session against the database in backend/.env, rolled back after each test.

    Imported lazily so pure unit tests never need a database connection.
    """
    from app.db.init_db import init_db
    from app.db.session import engine

    init_db(engine)
    with engine.connect() as conn:
        trans = conn.begin()
        sess = Session(bind=conn, join_transaction_mode="create_savepoint")
        try:
            yield sess
        finally:
            sess.close()
            trans.rollback()


@pytest.fixture
def client(session: Session) -> Iterator[TestClient]:
    """API client over an isolated dataset: only the seed rows, dated relative to API_TODAY.

    Existing rows are removed inside the test transaction, which is rolled back,
    so the real database is unchanged.
    """
    from fastapi.testclient import TestClient
    from sqlalchemy import delete

    from app.api.deps import get_db, get_today
    from app.db.seed import seed
    from app.main import app
    from app.models import AlertLog, AuditLog, Contract, Supplier, User

    for model in (AuditLog, AlertLog, Contract, Supplier, User):
        session.execute(delete(model))
    seed(session, API_TODAY, user_password=TEST_PASSWORD)

    app.dependency_overrides[get_db] = lambda: session
    app.dependency_overrides[get_today] = lambda: API_TODAY
    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.clear()
