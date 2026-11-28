from collections.abc import Iterator

import pytest
from sqlalchemy.orm import Session


@pytest.fixture
def session() -> Iterator[Session]:
    """Session against the database in backend/.env, rolled back after each test.

    Imported lazily so pure unit tests never need a database connection.
    """
    from app.db.base import Base
    from app.db.session import engine
    import app.models  # noqa: F401

    Base.metadata.create_all(engine)
    with engine.connect() as conn:
        trans = conn.begin()
        sess = Session(bind=conn, join_transaction_mode="create_savepoint")
        try:
            yield sess
        finally:
            sess.close()
            trans.rollback()
