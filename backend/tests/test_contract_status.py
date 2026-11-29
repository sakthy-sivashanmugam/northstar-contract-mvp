"""Unit tests for the user-facing contract status rule (no database)."""

from datetime import date, timedelta

import pytest

from app.models import LifecycleStatus
from app.services.contract_status import ContractStatus, can_set_expired, contract_status, status_filter

TODAY = date(2027, 3, 15)


@pytest.mark.parametrize(
    ("stored", "expected"),
    [
        (LifecycleStatus.NEW, ContractStatus.NEW),
        (LifecycleStatus.IN_PROGRESS, ContractStatus.IN_PROGRESS),
        (LifecycleStatus.ACTIVE, ContractStatus.ACTIVE),
        (LifecycleStatus.TERMINATED, ContractStatus.TERMINATED),
    ],
)
def test_stored_status_shown_until_end_date_passes(stored: LifecycleStatus, expected: ContractStatus) -> None:
    assert contract_status(stored, TODAY + timedelta(days=200), TODAY) is expected


@pytest.mark.parametrize("stored", list(LifecycleStatus))
def test_contract_ending_today_keeps_stored_status(stored: LifecycleStatus) -> None:
    assert contract_status(stored, TODAY, TODAY).value == stored.value


@pytest.mark.parametrize("stored", [LifecycleStatus.NEW, LifecycleStatus.IN_PROGRESS, LifecycleStatus.ACTIVE])
def test_past_end_date_is_expired(stored: LifecycleStatus) -> None:
    assert contract_status(stored, TODAY - timedelta(days=1), TODAY) is ContractStatus.EXPIRED


def test_terminated_stays_terminated_after_end_date() -> None:
    assert contract_status(LifecycleStatus.TERMINATED, TODAY - timedelta(days=1), TODAY) is ContractStatus.TERMINATED


def test_status_set_after_end_date_overrides_expired() -> None:
    end = TODAY - timedelta(days=10)
    shown = contract_status(LifecycleStatus.ACTIVE, end, TODAY, status_changed_on=end + timedelta(days=1))
    assert shown is ContractStatus.ACTIVE


@pytest.mark.parametrize("changed_days_after_end", [None, -30, 0])
def test_status_set_on_or_before_end_date_does_not_override(changed_days_after_end: int | None) -> None:
    end = TODAY - timedelta(days=10)
    changed = None if changed_days_after_end is None else end + timedelta(days=changed_days_after_end)
    assert contract_status(LifecycleStatus.ACTIVE, end, TODAY, changed) is ContractStatus.EXPIRED


@pytest.mark.parametrize(("days", "allowed"), [(-1, True), (0, False), (1, False)])
def test_expired_can_only_be_set_after_end_date(days: int, allowed: bool) -> None:
    assert can_set_expired(TODAY + timedelta(days=days), TODAY) is allowed


def test_expired_filter_excludes_terminated_and_requires_auto_expiry() -> None:
    criteria = status_filter(ContractStatus.EXPIRED)
    assert set(criteria.stored) == {LifecycleStatus.NEW, LifecycleStatus.IN_PROGRESS, LifecycleStatus.ACTIVE}
    assert criteria.expired is True


def test_terminated_filter_ignores_expiry() -> None:
    criteria = status_filter(ContractStatus.TERMINATED)
    assert criteria.stored == (LifecycleStatus.TERMINATED,)
    assert criteria.expired is None


@pytest.mark.parametrize("status", [ContractStatus.NEW, ContractStatus.IN_PROGRESS, ContractStatus.ACTIVE])
def test_stored_status_filter_excludes_auto_expired(status: ContractStatus) -> None:
    criteria = status_filter(status)
    assert criteria.stored == (LifecycleStatus(status.value),)
    assert criteria.expired is False
