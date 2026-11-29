"""Alert-log and audit-log persistence. No business rules here."""

from typing import Any

from psycopg import errors as pg_errors
from sqlalchemy import exists, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.models import AlertLog, AlertType, AuditLog
from app.models.alert_log import ALERT_ONCE_CONSTRAINT


def _alert_filter(contract_db_id: int, alert_type: AlertType) -> tuple[Any, Any]:
    return (AlertLog.contract_db_id == contract_db_id, AlertLog.alert_type == alert_type)


def lock_alert(session: Session, contract_db_id: int, alert_type: AlertType) -> AlertLog | None:
    """The alert row for (contract, alert_type), locked FOR UPDATE until the transaction ends.

    SKIP LOCKED: returns None, without waiting, when another transaction holds
    the lock. populate_existing: the returned row reflects the database as of
    the lock, not a stale copy already in the session.
    """
    return session.scalar(
        select(AlertLog)
        .where(*_alert_filter(contract_db_id, alert_type))
        .with_for_update(skip_locked=True)
        .execution_options(populate_existing=True)
    )


def alert_exists(session: Session, contract_db_id: int, alert_type: AlertType) -> bool:
    """Whether a committed alert row exists (locked or not)."""
    return bool(session.scalar(select(exists().where(*_alert_filter(contract_db_id, alert_type)))))


def add_alert(session: Session, alert: AlertLog) -> AlertLog:
    """Insert and flush, so the unique (contract, alert_type) constraint is checked now."""
    session.add(alert)
    session.flush()
    return alert


def is_alert_once_conflict(exc: IntegrityError) -> bool:
    """True only for a violation of the one-alert-per-contract unique constraint."""
    orig = exc.orig
    return isinstance(orig, pg_errors.UniqueViolation) and orig.diag.constraint_name == ALERT_ONCE_CONSTRAINT


def add_audit_event(
    session: Session,
    event_type: str,
    actor: str,
    contract_db_id: int | None,
    alert_log_id: int | None,
    details: dict[str, Any],
) -> AuditLog:
    """Append an audit record. Audit rows are never updated or deleted by the application."""
    event = AuditLog(
        event_type=event_type,
        actor=actor,
        contract_db_id=contract_db_id,
        alert_log_id=alert_log_id,
        details=details,
    )
    session.add(event)
    session.flush()
    return event
