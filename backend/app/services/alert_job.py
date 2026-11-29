"""90-day expiry alert execution.

Turns the Stage 2 eligibility rules (app.services.alerts) into an executable
run. For each eligible contract:

1. Resolve the recipient (Procurement Owner, or the shared mailbox fallback).
2. Lock the contract's existing alert row, or create it as PENDING
   (settled decision: one row per contract; retries update that same row).
3. Build the email and hand it to the `EmailSender` (a sandbox in the MVP).
4. Mark the row SENT, or FAILED with a short error message.
5. Append an audit record with the recipient, fallback flag and outcome.

Concurrency (two runs at once, or a run working from a stale candidate list):
- An existing row is locked with SELECT ... FOR UPDATE SKIP LOCKED and held
  until the caller commits. A row locked by another run is skipped, not waited
  for, and a row that is already SENT once locked is skipped.
- A new row is protected by the unique (contract, alert_type) constraint: the
  second run's insert fails and that contract is skipped. Any other database
  error is raised, never treated as a skip.

Transactions: this module never commits. `process_alert_candidate` works inside
the caller's transaction; `process_90_day_alerts` calls the caller's `commit`
after each contract, so one contract's result is durable before the next
contract starts and a lock is held only for one contract.
"""

from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from enum import StrEnum

from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import AlertLog, AlertStatus, AlertType, Contract
from app.notifications.email import EmailDeliveryError, EmailMessage, EmailSender
from app.repositories import alerts as alert_repo
from app.services.alerts import AlertCandidate, find_90_day_alert_candidates
from app.services.expiry import notice_period_warning

AUDIT_ACTOR = "system:expiry-alert-job"
EVENT_ALERT_SENT = "EXPIRY_ALERT_SENT"
EVENT_ALERT_FAILED = "EXPIRY_ALERT_FAILED"


class AlertOutcome(StrEnum):
    SENT = "SENT"
    FAILED = "FAILED"
    SKIPPED_ALREADY_SENT = "SKIPPED_ALREADY_SENT"  # sent by another run after the candidate list was built
    SKIPPED_LOCKED = "SKIPPED_LOCKED"  # another run holds this alert right now
    SKIPPED_CONFLICT = "SKIPPED_CONFLICT"  # another run created this alert first


@dataclass
class AlertRunResult:
    """Business contract IDs handled by one run."""

    sent: list[str] = field(default_factory=list)
    failed: list[str] = field(default_factory=list)
    skipped: list[str] = field(default_factory=list)  # handled by a concurrent run


def build_alert_email(candidate: AlertCandidate, today: date) -> EmailMessage:
    """The 90-day reminder for one contract. Plain text, sandbox delivery only."""
    c: Contract = candidate.contract
    days = candidate.days_until_expiry
    when = "today" if days == 0 else f"in {days} day{'s' if days != 1 else ''}"
    end = f"{c.end_date:%d %b %Y}"

    owner_line = (
        f"Procurement owner: {c.procurement_owner.full_name}"
        if c.procurement_owner is not None
        else "Procurement owner: Not assigned. This reminder was sent to the shared procurement mailbox."
    )
    lines = [
        f"The supplier contract {c.contract_id} expires {when}, on {end}.",
        "",
        f"Contract:          {c.contract_id} - {c.title}",
        f"Supplier:          {c.supplier.name}",
        f"Category:          {c.category}",
        f"End date:          {end} ({days} days from {today:%d %b %Y})",
        f"Notice period:     {c.notice_period_days} days",
        owner_line,
    ]
    warning = notice_period_warning(c.notice_period_days)
    if warning:
        lines += ["", f"Warning: {warning}"]
    lines += [
        "",
        "This is the single 90-day expiry reminder for this contract.",
        "Sent by Northstar Contracts via the email sandbox. No real email was delivered.",
    ]
    return EmailMessage(
        recipient=candidate.recipient.email,
        subject=f"Contract {c.contract_id} expires {when} ({end})",
        body="\n".join(lines),
    )


def process_90_day_alerts(
    session: Session,
    sender: EmailSender,
    today: date,
    now: datetime,
    shared_mailbox: str,
    commit: Callable[[], None],
) -> AlertRunResult:
    """Send the 90-day alert to every currently eligible contract.

    `today` drives eligibility; `now` is the timestamp recorded on sent alerts.
    Both are injected so tests never depend on the real clock. `commit` is
    supplied by the caller (normally `session.commit`) and called after each
    contract. If a contract raises, earlier contracts stay committed and the
    exception reaches the caller, which should roll back.
    """
    result = AlertRunResult()
    candidates = find_90_day_alert_candidates(session, today, shared_mailbox)
    commit()  # end the read transaction so no snapshot or lock spans the batch
    for candidate in candidates:
        outcome = process_alert_candidate(session, sender, candidate, today, now)
        commit()
        contract_id = candidate.contract.contract_id
        if outcome is AlertOutcome.SENT:
            result.sent.append(contract_id)
        elif outcome is AlertOutcome.FAILED:
            result.failed.append(contract_id)
        else:
            result.skipped.append(contract_id)
    return result


def process_alert_candidate(
    session: Session,
    sender: EmailSender,
    candidate: AlertCandidate,
    today: date,
    now: datetime,
) -> AlertOutcome:
    """Alert one contract inside the caller's transaction. Does not commit.

    The alert row stays locked until the caller ends the transaction.
    """
    try:
        with session.begin_nested():
            return _process_candidate(session, sender, candidate, today, now)
    except IntegrityError as exc:
        if alert_repo.is_alert_once_conflict(exc):
            return AlertOutcome.SKIPPED_CONFLICT
        raise


def _process_candidate(
    session: Session,
    sender: EmailSender,
    candidate: AlertCandidate,
    today: date,
    now: datetime,
) -> AlertOutcome:
    contract = candidate.contract
    recipient = candidate.recipient

    alert = alert_repo.lock_alert(session, contract.id, AlertType.EXPIRY_90_DAY)
    if alert is None:
        if alert_repo.alert_exists(session, contract.id, AlertType.EXPIRY_90_DAY):
            return AlertOutcome.SKIPPED_LOCKED
        alert = alert_repo.add_alert(
            session,
            AlertLog(
                contract_db_id=contract.id,
                alert_type=AlertType.EXPIRY_90_DAY,
                status=AlertStatus.PENDING,
                recipient_email=recipient.email,
                used_fallback=recipient.used_fallback,
            ),
        )
    elif alert.status is AlertStatus.SENT:
        return AlertOutcome.SKIPPED_ALREADY_SENT
    else:
        # Retry of a PENDING/FAILED row: address it to whoever is responsible now.
        alert.status = AlertStatus.PENDING
        alert.recipient_email = recipient.email
        alert.used_fallback = recipient.used_fallback

    try:
        sender.send(build_alert_email(candidate, today), now)
    except EmailDeliveryError as exc:
        alert.status = AlertStatus.FAILED
        alert.sent_at = None
        alert.error_message = str(exc)
        event_type = EVENT_ALERT_FAILED
    else:
        alert.status = AlertStatus.SENT
        alert.sent_at = now
        alert.error_message = None
        event_type = EVENT_ALERT_SENT
    session.flush()

    alert_repo.add_audit_event(
        session,
        event_type=event_type,
        actor=AUDIT_ACTOR,
        contract_db_id=contract.id,
        alert_log_id=alert.id,
        details={
            "contract_id": contract.contract_id,
            "alert_type": AlertType.EXPIRY_90_DAY.value,
            "recipient_email": recipient.email,
            "used_fallback": recipient.used_fallback,
            "days_until_expiry": candidate.days_until_expiry,
            "outcome": alert.status.value,
            "error_message": alert.error_message,
            "attempted_at": now.isoformat(),
        },
    )
    return AlertOutcome.SENT if alert.status is AlertStatus.SENT else AlertOutcome.FAILED
