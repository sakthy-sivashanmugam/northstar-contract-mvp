"""Create all tables in the configured database.

Usage (from backend/):  python -m app.db.init_db
Safe to re-run: existing tables are left unchanged.
"""

from app.db.base import Base
from app.db.session import engine
import app.models  # noqa: F401  # registers all models on Base.metadata


def init_db() -> None:
    Base.metadata.create_all(bind=engine)


if __name__ == "__main__":
    init_db()
    print(f"Created/verified tables: {', '.join(sorted(Base.metadata.tables))}")
