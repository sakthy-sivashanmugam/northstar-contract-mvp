"""90-day expiry alert eligibility and recipient resolution.

This module decides *who* should be alerted and *to which address*. It does
not send notifications and does not write alert_logs; that belongs to the
alert job in a later stage.

Eligibility for EXPIRY_90_DAY (given `today`):
    today <= end_date <= today + 90 days
    AND the contract is not Terminated (terminated contracts are not tracked for expiry)
    AND no existing alert_logs row for (contract, EXPIRY_90_DAY) with status SENT.

A PENDING or FAILED alert row does not block eligibility: per the settled
decision, delivery is retried by updating that same row on a later run.
Because the rule is "within the window and not yet sent" rather than "exactly
90 days away", contracts missed by an earlier run are caught up automatically.
"""

from dataclasses import dataclass
from datetime import date, timedelta

from sqlalchemy import and_, exists, select
from sqlalchemy.orm import Session, selectinload

from app.models import AlertLog, AlertStatus, AlertType, Contract, LifecycleStatus, User
from app.services.expiry import EXPIRY_WINDOW_DAYS, days_until_expiry


@dataclass(frozen=True)
class AlertRecipient:
    email: str
    used_fallback: bool


@dataclass(frozen=True)
class AlertCandidate:
    contract: Contract
    recipient: AlertRecipient
    days_until_expiry: int


def is_eligible_for_90_day_alert(end_date: date, today: date, already_sent: bool) -> bool:
    days = days_until_expiry(end_date, today)
    return 0 <= days <= EXPIRY_WINDOW_DAYS and not already_sent


def resolve_alert_recipient(procurement_owner: User | None, shared_mailbox: str) -> AlertRecipient:
    """Procurement Owner's email, or the shared mailbox when no owner is assigned."""
    if procurement_owner is not None:
        return AlertRecipient(email=procurement_owner.email, used_fallback=False)
    return AlertRecipient(email=shared_mailbox, used_fallback=True)


def find_90_day_alert_candidates(
    session: Session, today: date, shared_mailbox: str
) -> list[AlertCandidate]:
    """All contracts currently eligible for the 90-day alert, with their resolved recipient."""
    already_sent = exists().where(
        and_(
            AlertLog.contract_db_id == Contract.id,
            AlertLog.alert_type == AlertType.EXPIRY_90_DAY,
            AlertLog.status == AlertStatus.SENT,
        )
    )
    stmt = (
        select(Contract)
        .where(
            Contract.end_date >= today,
            Contract.end_date <= today + timedelta(days=EXPIRY_WINDOW_DAYS),
            Contract.lifecycle_status != LifecycleStatus.TERMINATED,
            ~already_sent,
        )
        .options(selectinload(Contract.procurement_owner))
        .order_by(Contract.end_date, Contract.contract_id)
    )
    return [
        AlertCandidate(
            contract=c,
            recipient=resolve_alert_recipient(c.procurement_owner, shared_mailbox),
            days_until_expiry=days_until_expiry(c.end_date, today),
        )
        for c in session.scalars(stmt)
    ]
