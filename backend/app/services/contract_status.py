"""User-facing contract status: New / In-progress / Active / Terminated / Expired.

New, In-progress, Active and Terminated are stored on the contract
(lifecycle_status) and changed by users; every contract starts as New.

Expired is automatic: once the end date has passed (a contract ending today is
not yet expired, matching the expiry rules) the contract shows Expired instead
of its stored status, with two exceptions:
  - a Terminated contract stays Terminated;
  - a status a user set after the end date (status_changed_on > end_date) wins.
Choosing Expired again (only possible after the end date) clears that override.

Terminated contracts are not tracked for expiry: they have no expiry bucket,
are left out of the expiry tabs and summary counts, and get no 90-day alert.

Pure functions; `today` is always passed in so behaviour is testable.
"""

from dataclasses import dataclass
from datetime import date
from enum import StrEnum

from app.models import LifecycleStatus


class ContractStatus(StrEnum):
    NEW = "NEW"
    IN_PROGRESS = "IN_PROGRESS"
    ACTIVE = "ACTIVE"
    TERMINATED = "TERMINATED"
    EXPIRED = "EXPIRED"


_EXPIRES_WITH_END_DATE = (LifecycleStatus.NEW, LifecycleStatus.IN_PROGRESS, LifecycleStatus.ACTIVE)


_ALL_STORED = tuple(LifecycleStatus)


def tracks_expiry(stored: LifecycleStatus) -> bool:
    """False for Terminated contracts: they are not heading for expiry."""
    return stored is not LifecycleStatus.TERMINATED


def overrides_expiry(end_date: date, status_changed_on: date | None) -> bool:
    """True when a user set the status after the contract's end date."""
    return status_changed_on is not None and status_changed_on > end_date


def contract_status(
    stored: LifecycleStatus, end_date: date, today: date, status_changed_on: date | None = None
) -> ContractStatus:
    if stored is LifecycleStatus.TERMINATED:
        return ContractStatus.TERMINATED
    if end_date < today and not overrides_expiry(end_date, status_changed_on):
        return ContractStatus.EXPIRED
    return ContractStatus(stored.value)


def can_set_expired(end_date: date, today: date) -> bool:
    """Expired can only be chosen once the end date has passed."""
    return end_date < today


def allowed_statuses(end_date: date, today: date) -> tuple[ContractStatus, ...]:
    """Statuses a user may choose for this contract today."""
    settable = (ContractStatus.NEW, ContractStatus.IN_PROGRESS, ContractStatus.ACTIVE, ContractStatus.TERMINATED)
    return (*settable, ContractStatus.EXPIRED) if can_set_expired(end_date, today) else settable


@dataclass(frozen=True)
class StatusCriteria:
    """A status filter as database criteria.

    stored: the stored lifecycle_status must be one of these.
    expired: True = must currently show as automatically expired; False = must not;
        None = either. "Automatically expired" means end_date < today and no user
        status change after the end date (must agree with contract_status()).
    """

    stored: tuple[LifecycleStatus, ...]
    expired: bool | None


# Contracts that appear in the expiry tabs, buckets and summary counts.
EXPIRY_TRACKED = StatusCriteria(_EXPIRES_WITH_END_DATE, expired=None)
MATCH_ALL = StatusCriteria(_ALL_STORED, expired=None)


def combine_criteria(a: StatusCriteria, b: StatusCriteria) -> StatusCriteria | None:
    """Both criteria at once, or None when no contract can satisfy both."""
    stored = tuple(s for s in a.stored if s in b.stored)
    if not stored or (a.expired is not None and b.expired is not None and a.expired != b.expired):
        return None
    return StatusCriteria(stored, a.expired if a.expired is not None else b.expired)


def status_filter(status: ContractStatus) -> StatusCriteria:
    if status is ContractStatus.EXPIRED:
        return StatusCriteria(_EXPIRES_WITH_END_DATE, expired=True)
    if status is ContractStatus.TERMINATED:
        return StatusCriteria((LifecycleStatus.TERMINATED,), expired=None)
    return StatusCriteria((LifecycleStatus(status.value),), expired=False)
