"""Unit tests for expiry status, bucket and notice-period rules (no database)."""

from datetime import date, timedelta

import pytest

from app.services.expiry import (
    ExpiryBucket,
    ExpiryStatus,
    days_until_expiry,
    expiry_bucket,
    expiry_status,
    notice_period_warning,
)

TODAY = date(2027, 3, 15)


def end_in(days: int) -> date:
    return TODAY + timedelta(days=days)


@pytest.mark.parametrize(
    ("days", "status", "bucket"),
    [
        (91, ExpiryStatus.ACTIVE, None),
        (90, ExpiryStatus.EXPIRING_SOON, ExpiryBucket.DAYS_61_90),
        (61, ExpiryStatus.EXPIRING_SOON, ExpiryBucket.DAYS_61_90),
        (60, ExpiryStatus.EXPIRING_SOON, ExpiryBucket.DAYS_31_60),
        (31, ExpiryStatus.EXPIRING_SOON, ExpiryBucket.DAYS_31_60),
        (30, ExpiryStatus.EXPIRING_SOON, ExpiryBucket.DAYS_0_30),
        (0, ExpiryStatus.EXPIRING_SOON, ExpiryBucket.DAYS_0_30),
        (-1, ExpiryStatus.EXPIRED, None),
    ],
)
def test_status_and_bucket_boundaries(days: int, status: ExpiryStatus, bucket: ExpiryBucket | None) -> None:
    assert expiry_status(end_in(days), TODAY) == status
    assert expiry_bucket(end_in(days), TODAY) == bucket


def test_long_active_and_long_expired_have_no_bucket() -> None:
    assert expiry_status(end_in(400), TODAY) == ExpiryStatus.ACTIVE
    assert expiry_bucket(end_in(400), TODAY) is None
    assert expiry_status(end_in(-365), TODAY) == ExpiryStatus.EXPIRED
    assert expiry_bucket(end_in(-365), TODAY) is None


def test_days_until_expiry_crosses_month_and_leap_day() -> None:
    assert days_until_expiry(date(2028, 3, 1), date(2028, 2, 28)) == 2  # 2028 is a leap year


def test_bucket_values_match_api_labels() -> None:
    assert [b.value for b in ExpiryBucket] == ["0_30", "31_60", "61_90"]


def test_notice_period_90_has_no_warning() -> None:
    assert notice_period_warning(90) is None


def test_notice_period_91_has_warning() -> None:
    warning = notice_period_warning(91)
    assert warning is not None
    assert "91 days" in warning


def test_notice_period_zero_has_no_warning() -> None:
    assert notice_period_warning(0) is None
