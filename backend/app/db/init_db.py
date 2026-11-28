"""Create all tables in the configured database.

Usage (from backend/):  python -m app.db.init_db
Safe to re-run: existing tables are left unchanged.

create_all() never alters existing tables, so columns added after Stage 1.1
are applied below with idempotent ALTER statements. This is an interim
measure until schema migrations (e.g. Alembic) are adopted.
"""

from sqlalchemy import Engine, text

from app.db.base import Base
from app.db.session import engine
import app.models  # noqa: F401  # registers all models on Base.metadata

_ADDITIVE_UPGRADES = (
    # Stage 3: login credentials for seeded users.
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash VARCHAR(255)",
)


def init_db(bind: Engine = engine) -> None:
    Base.metadata.create_all(bind=bind)
    with bind.begin() as conn:
        for statement in _ADDITIVE_UPGRADES:
            conn.execute(text(statement))


if __name__ == "__main__":
    init_db()
    print(f"Created/verified tables: {', '.join(sorted(Base.metadata.tables))}")
