"""Contract database queries. No business rules here: status/bucket filters
arrive already translated into end-date ranges by the service layer."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import ColumnElement, Select, and_, case, func, not_, or_, select, text
from sqlalchemy.orm import Session, selectinload

from app.models import AuditLog, Contract, LifecycleStatus, Supplier, User

CONTRACT_ID_LOCK_KEY = 782461903154


@dataclass(frozen=True)
class ContractQuery:
    search: str | None = None  # substring of contract_id or supplier name, case-insensitive
    category: str | None = None  # exact match, case-insensitive
    procurement_owner_id: int | None = None
    lifecycle_statuses: Sequence[LifecycleStatus] | None = None  # stored value is one of these
    # True/False: contract must / must not be automatically expired on `as_of` (see auto_expired()).
    expired: bool | None = None
    as_of: date | None = None
    start_date_from: date | None = None
    start_date_to: date | None = None
    # Each (min, max) range is applied with AND; None bounds are open.
    end_date_ranges: Sequence[tuple[date | None, date | None]] = field(default_factory=tuple)


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


def auto_expired(as_of: date) -> ColumnElement[bool]:
    """SQL form of the automatic-Expired rule in app.services.contract_status:
    end date passed and no user status change after the end date. Tests keep them in agreement."""
    return and_(
        Contract.end_date < as_of,
        or_(Contract.status_changed_on.is_(None), Contract.status_changed_on <= Contract.end_date),
    )


def _filtered(query: ContractQuery) -> Select[tuple[Contract]]:
    stmt = select(Contract).join(Contract.supplier)
    if query.search:
        pattern = f"%{_escape_like(query.search.strip())}%"
        stmt = stmt.where(
            or_(
                Contract.contract_id.ilike(pattern, escape="\\"),
                Supplier.name.ilike(pattern, escape="\\"),
            )
        )
    if query.category:
        stmt = stmt.where(func.lower(Contract.category) == query.category.strip().lower())
    if query.procurement_owner_id is not None:
        stmt = stmt.where(Contract.procurement_owner_id == query.procurement_owner_id)
    if query.lifecycle_statuses is not None:
        stmt = stmt.where(Contract.lifecycle_status.in_(query.lifecycle_statuses))
    if query.expired is not None:
        if query.as_of is None:
            raise ValueError("as_of is required with expired")
        clause = auto_expired(query.as_of)
        stmt = stmt.where(clause if query.expired else not_(clause))
    if query.start_date_from:
        stmt = stmt.where(Contract.start_date >= query.start_date_from)
    if query.start_date_to:
        stmt = stmt.where(Contract.start_date <= query.start_date_to)
    for low, high in query.end_date_ranges:
        if low is not None:
            stmt = stmt.where(Contract.end_date >= low)
        if high is not None:
            stmt = stmt.where(Contract.end_date <= high)
    return stmt


def list_contracts(
    session: Session, query: ContractQuery, offset: int, limit: int
) -> tuple[list[Contract], int]:
    """One page of contracts, soonest end date first, plus the total match count."""
    stmt = _filtered(query)
    total = session.scalar(select(func.count()).select_from(stmt.subquery())) or 0
    page = session.scalars(
        stmt.options(selectinload(Contract.supplier), selectinload(Contract.procurement_owner))
        .order_by(Contract.end_date.asc(), Contract.contract_id.asc())
        .offset(offset)
        .limit(limit)
    ).all()
    return list(page), total


def get_contract_with_details(session: Session, contract_pk: int) -> Contract | None:
    return session.scalar(
        select(Contract)
        .where(Contract.id == contract_pk)
        .options(
            selectinload(Contract.supplier),
            selectinload(Contract.procurement_owner),
            selectinload(Contract.business_owner),
            selectinload(Contract.alert_logs),
        )
    )


def lock_contract_id_generation(session: Session) -> None:
    session.execute(text("SELECT pg_advisory_xact_lock(:lock_key)"), {"lock_key": CONTRACT_ID_LOCK_KEY})


def next_contract_identifier(session: Session) -> str:
    identifiers = session.scalars(select(Contract.contract_id)).all()
    numbers = [
        int(suffix)
        for identifier in identifiers
        if (suffix := identifier.removeprefix("NS-CON-")).isdigit()
    ]
    return f"NS-CON-{max(numbers, default=1000) + 1:04d}"


def get_supplier(session: Session, supplier_id: int) -> Supplier | None:
    return session.get(Supplier, supplier_id)


def get_user(session: Session, user_id: int) -> User | None:
    return session.get(User, user_id)


def add_contract(session: Session, contract: Contract) -> Contract:
    session.add(contract)
    session.flush()
    return contract


def add_audit_log(session: Session, entry: AuditLog) -> None:
    session.add(entry)
    session.flush()


def count_contracts_by_date_ranges(
    session: Session, ranges: dict[str, tuple[date | None, date | None]]
) -> dict[str, int]:
    """Count matching contracts for each inclusive date range in one query."""
    counts = []
    for label, (low, high) in ranges.items():
        conditions = []
        if low is not None:
            conditions.append(Contract.end_date >= low)
        if high is not None:
            conditions.append(Contract.end_date <= high)
        condition = and_(*conditions) if conditions else Contract.id.is_not(None)
        counts.append(func.count(case((condition, Contract.id))).label(label))
    row = session.execute(select(*counts)).one()
    return {label: row._mapping[label] for label in ranges}
