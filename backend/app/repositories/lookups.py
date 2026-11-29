"""Read-only queries for filter dropdown options."""

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Contract, Supplier, User, UserRole


def list_categories(session: Session) -> list[str]:
    """Distinct contract categories currently in use, alphabetical."""
    return list(session.scalars(select(Contract.category).distinct().order_by(Contract.category)))


def list_assigned_procurement_owners(session: Session) -> list[User]:
    """Users currently assigned as Procurement Owner on at least one contract, by name."""
    assigned = select(Contract.procurement_owner_id).where(Contract.procurement_owner_id.is_not(None))
    return list(
        session.scalars(select(User).where(User.id.in_(assigned)).order_by(User.full_name, User.id))
    )


def list_users_by_role(session: Session, role: UserRole) -> list[User]:
    return list(
        session.scalars(select(User).where(User.role == role).order_by(User.full_name, User.id))
    )


def list_suppliers(session: Session) -> list[Supplier]:
    return list(session.scalars(select(Supplier).order_by(Supplier.name, Supplier.id)))
