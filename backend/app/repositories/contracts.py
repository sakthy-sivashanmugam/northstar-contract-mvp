"""Contract database queries. No business rules here: status/bucket filters
arrive already translated into end-date ranges by the service layer."""

from collections.abc import Sequence
from dataclasses import dataclass, field
from datetime import date

from sqlalchemy import Select, func, or_, select
from sqlalchemy.orm import Session, selectinload

from app.models import Contract, Supplier


@dataclass(frozen=True)
class ContractQuery:
    search: str | None = None  # substring of contract_id or supplier name, case-insensitive
    category: str | None = None  # exact match, case-insensitive
    procurement_owner_id: int | None = None
    start_date_from: date | None = None
    start_date_to: date | None = None
    # Each (min, max) range is applied with AND; None bounds are open.
    end_date_ranges: Sequence[tuple[date | None, date | None]] = field(default_factory=tuple)


def _escape_like(value: str) -> str:
    return value.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")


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


def list_end_dates(session: Session) -> list[date]:
    return list(session.scalars(select(Contract.end_date)))
