"""The hand-written upgrade DDL must stay in step with the model (no database needed)."""

from app.db.init_db import _ADDITIVE_UPGRADES, LIFECYCLE_CHECK
from app.models import LifecycleStatus


def test_lifecycle_check_lists_every_status() -> None:
    listed = LIFECYCLE_CHECK.split("IN (", 1)[1].rstrip(")").replace("'", "").split(", ")
    assert set(listed) == {s.value for s in LifecycleStatus}


def test_upgrades_use_the_same_lifecycle_check() -> None:
    lifecycle_statements = [s for s in _ADDITIVE_UPGRADES if "ck_contracts_lifecycle_status" in s]
    assert lifecycle_statements
    for statement in lifecycle_statements:
        assert LIFECYCLE_CHECK in statement
