"""Deterministic, re-runnable seed data for local development.

Usage (from backend/):  python -m app.db.seed

- All names, emails and contracts are fictional (emails use the reserved
  `.example` domain).
- Contract dates are relative to "today", so every expiry scenario stays
  meaningful whenever the seed is run.
- Idempotent upsert on natural keys (users.email, suppliers.name,
  contracts.contract_id): re-running updates the seeded rows back to their
  defined values (dates re-anchored to today) and never creates duplicates.
- Seeded users get the local-dev login password from SEED_USER_PASSWORD (if set).
- No alert_logs or audit_logs are seeded: those are produced by the alert job
  (a later stage). Existing alert/audit rows are never touched.

This module defines data only. Expiry status/bucket rules live in the service
layer (next stage), not here.
"""

from dataclasses import dataclass
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.core.security import hash_password
from app.models import Contract, LifecycleStatus, RenewalType, Supplier, User, UserRole


@dataclass(frozen=True)
class UserSeed:
    email: str
    full_name: str
    role: UserRole


@dataclass(frozen=True)
class ContractSeed:
    contract_id: str
    scenario: str  # documentation / verification label only; not stored
    title: str
    category: str
    supplier: str
    procurement_owner_email: str | None
    business_owner_email: str | None
    days_until_end: int  # end_date = today + days_until_end
    term_days: int  # start_date = end_date - term_days
    contract_value: Decimal | None
    currency: str
    renewal_type: RenewalType
    notice_period_days: int
    # User-maintained status; running sample contracts are already Active.
    lifecycle_status: LifecycleStatus = LifecycleStatus.ACTIVE


USERS: tuple[UserSeed, ...] = (
    UserSeed("priya.raman@northstar.example", "Priya Raman", UserRole.PROCUREMENT_USER),
    UserSeed("tom.ellis@northstar.example", "Tom Ellis", UserRole.PROCUREMENT_USER),
    UserSeed("grace.okafor@northstar.example", "Grace Okafor", UserRole.PROCUREMENT_USER),
    UserSeed("daniel.moreau@northstar.example", "Daniel Moreau", UserRole.BUSINESS_OWNER),
    UserSeed("aisha.khan@northstar.example", "Aisha Khan", UserRole.BUSINESS_OWNER),
    UserSeed("lukas.berg@northstar.example", "Lukas Berg", UserRole.BUSINESS_OWNER),
)

SUPPLIERS: tuple[str, ...] = (
    "Brightwave Cloud Services Ltd",
    "Harbourline Logistics",
    "Meridian Facilities Group",
    "Copperleaf Office Supplies",
    "Fjordbyte Software AS",
    "Kestrel Security Services",
)

CONTRACTS: tuple[ContractSeed, ...] = (
    ContractSeed(
        "NS-CON-1001", "active_over_90", "Cloud Hosting Platform", "IT Infrastructure",
        "Brightwave Cloud Services Ltd", "priya.raman@northstar.example", "daniel.moreau@northstar.example",
        days_until_end=240, term_days=1095, contract_value=Decimal("480000.00"), currency="GBP",
        renewal_type=RenewalType.AUTO_RENEWAL, notice_period_days=60,
    ),
    ContractSeed(
        "NS-CON-1002", "active_over_90", "Office Stationery Framework", "Office Supplies",
        "Copperleaf Office Supplies", "tom.ellis@northstar.example", "aisha.khan@northstar.example",
        days_until_end=400, term_days=730, contract_value=Decimal("35000.00"), currency="GBP",
        renewal_type=RenewalType.MANUAL_RENEWAL, notice_period_days=30,
        lifecycle_status=LifecycleStatus.NEW,
    ),
    ContractSeed(
        "NS-CON-1003", "active_boundary_91", "Warehouse Freight Services", "Logistics",
        "Harbourline Logistics", "grace.okafor@northstar.example", "lukas.berg@northstar.example",
        days_until_end=91, term_days=730, contract_value=Decimal("212500.00"), currency="EUR",
        renewal_type=RenewalType.MANUAL_RENEWAL, notice_period_days=60,
    ),
    ContractSeed(
        "NS-CON-1004", "expiring_0_30", "Site Security Guarding", "Facilities",
        "Kestrel Security Services", "priya.raman@northstar.example", "lukas.berg@northstar.example",
        days_until_end=12, term_days=730, contract_value=Decimal("156000.00"), currency="GBP",
        renewal_type=RenewalType.MANUAL_RENEWAL, notice_period_days=30,
        lifecycle_status=LifecycleStatus.IN_PROGRESS,
    ),
    ContractSeed(
        "NS-CON-1005", "expiring_31_60", "ERP Support Licences", "Software",
        "Fjordbyte Software AS", "tom.ellis@northstar.example", "daniel.moreau@northstar.example",
        days_until_end=45, term_days=365, contract_value=Decimal("92000.00"), currency="EUR",
        renewal_type=RenewalType.AUTO_RENEWAL, notice_period_days=30,
    ),
    ContractSeed(
        "NS-CON-1006", "expiring_61_90", "Facilities Maintenance", "Facilities",
        "Meridian Facilities Group", "grace.okafor@northstar.example", "aisha.khan@northstar.example",
        days_until_end=75, term_days=1095, contract_value=Decimal("310000.00"), currency="GBP",
        renewal_type=RenewalType.MANUAL_RENEWAL, notice_period_days=60,
    ),
    ContractSeed(
        "NS-CON-1007", "exactly_90", "Courier and Parcel Services", "Logistics",
        "Harbourline Logistics", "priya.raman@northstar.example", "aisha.khan@northstar.example",
        days_until_end=90, term_days=730, contract_value=Decimal("48000.00"), currency="GBP",
        # Notice period of exactly 90 days: must NOT be flagged (> 90 only).
        renewal_type=RenewalType.NO_RENEWAL, notice_period_days=90,
    ),
    ContractSeed(
        "NS-CON-1008", "expired", "Legacy Backup Service", "IT Infrastructure",
        "Brightwave Cloud Services Ltd", "tom.ellis@northstar.example", "daniel.moreau@northstar.example",
        days_until_end=-20, term_days=730, contract_value=Decimal("27500.00"), currency="USD",
        renewal_type=RenewalType.NO_RENEWAL, notice_period_days=30,
    ),
    ContractSeed(
        "NS-CON-1009", "missing_procurement_owner", "Cleaning Services", "Facilities",
        "Meridian Facilities Group", None, "lukas.berg@northstar.example",
        days_until_end=80, term_days=730, contract_value=Decimal("64000.00"), currency="GBP",
        renewal_type=RenewalType.MANUAL_RENEWAL, notice_period_days=30,
    ),
    ContractSeed(
        "NS-CON-1010", "notice_over_90", "Enterprise Software Licence Agreement", "Software",
        "Fjordbyte Software AS", "grace.okafor@northstar.example", "daniel.moreau@northstar.example",
        days_until_end=200, term_days=1095, contract_value=Decimal("750000.00"), currency="EUR",
        renewal_type=RenewalType.AUTO_RENEWAL, notice_period_days=180,
    ),
)


def seed(session: Session, today: date | None = None, user_password: str | None = None) -> None:
    """Upsert all seed rows. Flushes but does not commit; the caller owns the transaction.

    If `user_password` is given, every seeded user gets that (local-dev) login
    password; otherwise existing password hashes are left unchanged.
    """
    today = today or date.today()
    password_hash = hash_password(user_password) if user_password else None

    users_by_email: dict[str, User] = {}
    for u in USERS:
        user = session.scalar(select(User).where(User.email == u.email))
        if user is None:
            user = User(email=u.email)
            session.add(user)
        user.full_name = u.full_name
        user.role = u.role
        if password_hash is not None:
            user.password_hash = password_hash
        users_by_email[u.email] = user

    suppliers_by_name: dict[str, Supplier] = {}
    for name in SUPPLIERS:
        supplier = session.scalar(select(Supplier).where(Supplier.name == name))
        if supplier is None:
            supplier = Supplier(name=name)
            session.add(supplier)
        suppliers_by_name[name] = supplier

    session.flush()  # assign ids before contracts reference them

    for c in CONTRACTS:
        contract = session.scalar(select(Contract).where(Contract.contract_id == c.contract_id))
        if contract is None:
            contract = Contract(contract_id=c.contract_id)
            session.add(contract)
        end_date = today + timedelta(days=c.days_until_end)
        contract.title = c.title
        contract.category = c.category
        contract.supplier_id = suppliers_by_name[c.supplier].id
        contract.procurement_owner_id = (
            users_by_email[c.procurement_owner_email].id if c.procurement_owner_email else None
        )
        contract.business_owner_id = (
            users_by_email[c.business_owner_email].id if c.business_owner_email else None
        )
        contract.end_date = end_date
        contract.start_date = end_date - timedelta(days=c.term_days)
        contract.contract_value = c.contract_value
        contract.currency = c.currency
        contract.renewal_type = c.renewal_type
        contract.notice_period_days = c.notice_period_days
        contract.lifecycle_status = c.lifecycle_status

    session.flush()


def main() -> None:
    from app.core.config import get_settings
    from app.db.session import SessionLocal  # imported here so seed data is importable without a DB

    today = date.today()
    password = get_settings().seed_user_password
    with SessionLocal() as session, session.begin():
        seed(session, today, password.get_secret_value() if password else None)
    print(
        f"Seeded {len(USERS)} users, {len(SUPPLIERS)} suppliers, "
        f"{len(CONTRACTS)} contracts (dates relative to {today.isoformat()})."
    )
    if password is None:
        print("  SEED_USER_PASSWORD not set: seeded users' login passwords were left unchanged.")
    for c in CONTRACTS:
        print(f"  {c.contract_id}  {c.scenario:<26} end = today {c.days_until_end:+d}d")


if __name__ == "__main__":
    main()
