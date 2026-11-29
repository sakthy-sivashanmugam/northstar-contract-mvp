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

# Fixed DDL literals (no string building). Must list every LifecycleStatus value;
# tests/test_init_db.py enforces this.
LIFECYCLE_CHECK = "CHECK (lifecycle_status IN ('NEW', 'IN_PROGRESS', 'ACTIVE', 'TERMINATED'))"

_ADDITIVE_UPGRADES = (
    # Stage 3: login credentials for seeded users.
    "ALTER TABLE users ADD COLUMN IF NOT EXISTS password_hash VARCHAR(255)",
    # User-maintained contract status; existing rows start as NEW.
    "ALTER TABLE contracts ADD COLUMN IF NOT EXISTS lifecycle_status VARCHAR(32) NOT NULL DEFAULT 'NEW' "
    "CONSTRAINT ck_contracts_lifecycle_status "
    "CHECK (lifecycle_status IN ('NEW', 'IN_PROGRESS', 'ACTIVE', 'TERMINATED'))",
    "CREATE INDEX IF NOT EXISTS ix_contracts_lifecycle_status ON contracts (lifecycle_status)",
    # A status set after the end date overrides the automatic Expired.
    "ALTER TABLE contracts ADD COLUMN IF NOT EXISTS status_changed_on DATE",
    # TERMINATED added later: widen the check constraint once, only if it lacks the value.
    "DO $$ BEGIN "
    "IF NOT EXISTS (SELECT 1 FROM pg_constraint WHERE conname = 'ck_contracts_lifecycle_status' "
    "AND pg_get_constraintdef(oid) LIKE '%TERMINATED%') THEN "
    "ALTER TABLE contracts DROP CONSTRAINT IF EXISTS ck_contracts_lifecycle_status; "
    "ALTER TABLE contracts ADD CONSTRAINT ck_contracts_lifecycle_status "
    "CHECK (lifecycle_status IN ('NEW', 'IN_PROGRESS', 'ACTIVE', 'TERMINATED')); "
    "END IF; END $$",
)


def init_db(bind: Engine = engine) -> None:
    Base.metadata.create_all(bind=bind)
    with bind.begin() as conn:
        for statement in _ADDITIVE_UPGRADES:
            conn.execute(text(statement))


if __name__ == "__main__":
    init_db()
    print(f"Created/verified tables: {', '.join(sorted(Base.metadata.tables))}")
