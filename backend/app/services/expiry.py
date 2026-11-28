"""Contract expiry rules: status, bucket and notice-period warning.

Pure functions with no database or framework dependencies. Every function
takes `today` explicitly so boundary behaviour is deterministic and testable.

days_until_expiry = (end_date - today).days

    days < 0          -> EXPIRED        (no bucket)
    0  <= days <= 30  -> EXPIRING_SOON  bucket 0_30
    31 <= days <= 60  -> EXPIRING_SOON  bucket 31_60
    61 <= days <= 90  -> EXPIRING_SOON  bucket 61_90
    days > 90         -> ACTIVE         (no bucket)

A contract ending today (days == 0) is EXPIRING_SOON, not EXPIRED.
"""

from datetime import date, timedelta
from enum import StrEnum

EXPIRY_WINDOW_DAYS = 90
NOTICE_PERIOD_WARNING_THRESHOLD_DAYS = 90


class ExpiryStatus(StrEnum):
    ACTIVE = "ACTIVE"
    EXPIRING_SOON = "EXPIRING_SOON"
    EXPIRED = "EXPIRED"


class ExpiryBucket(StrEnum):
    DAYS_0_30 = "0_30"
    DAYS_31_60 = "31_60"
    DAYS_61_90 = "61_90"


def days_until_expiry(end_date: date, today: date) -> int:
    """Whole days from today to end_date (negative once expired)."""
    return (end_date - today).days


def expiry_status(end_date: date, today: date) -> ExpiryStatus:
    days = days_until_expiry(end_date, today)
    if days < 0:
        return ExpiryStatus.EXPIRED
    if days <= EXPIRY_WINDOW_DAYS:
        return ExpiryStatus.EXPIRING_SOON
    return ExpiryStatus.ACTIVE


def expiry_bucket(end_date: date, today: date) -> ExpiryBucket | None:
    """Bucket for contracts expiring within 90 days; None for expired or active contracts."""
    days = days_until_expiry(end_date, today)
    if days < 0 or days > EXPIRY_WINDOW_DAYS:
        return None
    if days <= 30:
        return ExpiryBucket.DAYS_0_30
    if days <= 60:
        return ExpiryBucket.DAYS_31_60
    return ExpiryBucket.DAYS_61_90


EndDateRange = tuple[date | None, date | None]  # inclusive (min, max); None = unbounded


def end_date_range_for_status(status: ExpiryStatus, today: date) -> EndDateRange:
    """Inclusive end_date range whose contracts have `status` on `today`.

    Lets queries filter in the database while the thresholds stay defined here.
    Must agree with expiry_status(); tests enforce this.
    """
    if status is ExpiryStatus.EXPIRED:
        return (None, today - timedelta(days=1))
    if status is ExpiryStatus.EXPIRING_SOON:
        return (today, today + timedelta(days=EXPIRY_WINDOW_DAYS))
    return (today + timedelta(days=EXPIRY_WINDOW_DAYS + 1), None)


_BUCKET_DAY_RANGES: dict[ExpiryBucket, tuple[int, int]] = {
    ExpiryBucket.DAYS_0_30: (0, 30),
    ExpiryBucket.DAYS_31_60: (31, 60),
    ExpiryBucket.DAYS_61_90: (61, 90),
}


def end_date_range_for_bucket(bucket: ExpiryBucket, today: date) -> EndDateRange:
    """Inclusive end_date range whose contracts fall in `bucket` on `today`.

    Must agree with expiry_bucket(); tests enforce this.
    """
    low, high = _BUCKET_DAY_RANGES[bucket]
    return (today + timedelta(days=low), today + timedelta(days=high))


def notice_period_warning(notice_period_days: int) -> str | None:
    """Warning text when the notice period exceeds 90 days; None otherwise (including exactly 90)."""
    if notice_period_days > NOTICE_PERIOD_WARNING_THRESHOLD_DAYS:
        return (
            f"Notice period of {notice_period_days} days exceeds "
            f"{NOTICE_PERIOD_WARNING_THRESHOLD_DAYS} days: the 90-day expiry reminder "
            "will arrive after the notice deadline."
        )
    return None
