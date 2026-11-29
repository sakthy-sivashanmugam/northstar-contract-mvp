"""Optional bulk sample data for local development: 200 extra contracts.

Usage (from backend/, after `python -m app.db.seed`):  python -m app.db.seed_bulk

- Adds contracts NS-CON-2001 .. NS-CON-2200 so lists, paging and filters can be
  tried with a realistic volume. The core seed (app.db.seed) and the tests'
  dataset are unchanged.
- Fictional data only: generated supplier names, seeded users, `.example` emails.
- Deterministic (fixed random seed) and idempotent: re-running upserts the same
  rows by contract_id, re-anchoring dates to today, and never adds duplicates.
- Dates are relative to today and spread over every status and bucket,
  including expired contracts, missing owners and notice periods over 90 days.
"""

import random
from datetime import date, timedelta
from decimal import Decimal

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.db.seed import USERS
from app.models import Contract, LifecycleStatus, RenewalType, Supplier, User, UserRole

BULK_COUNT = 200
FIRST_NUMBER = 2001
RANDOM_SEED = 20261128

_SUPPLIER_STEMS = (
    "Alderbrook", "Bluefinch", "Cobaltway", "Driftwood", "Emberline", "Foxglove",
    "Granitepeak", "Hollowmere", "Ironbark", "Juniper", "Kingfisher", "Larchfield",
    "Moorgate", "Northwind", "Oakhaven", "Pinecrest", "Quarrystone", "Redfern",
    "Silverbirch", "Thistledown",
)
_SUPPLIER_KINDS = ("Ltd", "Group", "Services", "Solutions", "Partners")

# category -> title stems used for that category
_CATEGORIES: dict[str, tuple[str, ...]] = {
    "IT Infrastructure": ("Data Centre Hosting", "Network Support", "Backup Services", "Server Maintenance"),
    "Software": ("Licence Subscription", "SaaS Platform", "Support and Maintenance", "Analytics Tooling"),
    "Facilities": ("Cleaning Services", "Building Maintenance", "Catering", "Waste Management"),
    "Logistics": ("Freight Forwarding", "Courier Services", "Warehousing", "Fleet Leasing"),
    "Professional Services": ("Audit Services", "Legal Advisory", "Recruitment", "Consulting Framework"),
    "Office Supplies": ("Stationery Supply", "Print Services", "Furniture Supply", "Workplace Equipment"),
    "Security": ("Manned Guarding", "Access Control", "CCTV Monitoring", "Penetration Testing"),
}
_CURRENCIES = ("GBP", "GBP", "GBP", "EUR", "EUR", "USD", "CHF", "SEK", "NOK", "PLN")
_NOTICE_DAYS = (30, 30, 30, 45, 60, 60, 90, 90, 120, 180)
# (weight, min days_until_end, max days_until_end): covers every status/bucket.
_END_BANDS = ((15, -180, -1), (12, 0, 30), (12, 31, 60), (12, 61, 90), (49, 91, 900))


def _supplier_names() -> list[str]:
    return [f"{stem} {_SUPPLIER_KINDS[i % len(_SUPPLIER_KINDS)]}" for i, stem in enumerate(_SUPPLIER_STEMS)]


def seed_bulk(session: Session, today: date | None = None) -> int:
    """Upsert the bulk contracts. Flushes but does not commit; returns the count."""
    today = today or date.today()
    rng = random.Random(RANDOM_SEED)
    status_rng = random.Random(RANDOM_SEED + 1)  # separate, so adding statuses kept existing rows unchanged

    users = {u.email: session.scalar(select(User).where(User.email == u.email)) for u in USERS}
    if any(user is None for user in users.values()):
        raise SystemExit("Seeded users are missing. Run `python -m app.db.seed` first.")
    procurement = [u for u in users.values() if u is not None and u.role == UserRole.PROCUREMENT_USER]
    business = [u for u in users.values() if u is not None and u.role == UserRole.BUSINESS_OWNER]

    suppliers: list[Supplier] = []
    for name in _supplier_names():
        supplier = session.scalar(select(Supplier).where(Supplier.name == name))
        if supplier is None:
            supplier = Supplier(name=name)
            session.add(supplier)
        suppliers.append(supplier)
    session.flush()

    weights = [band[0] for band in _END_BANDS]
    for n in range(FIRST_NUMBER, FIRST_NUMBER + BULK_COUNT):
        contract_id = f"NS-CON-{n}"
        category = rng.choice(list(_CATEGORIES))
        supplier = rng.choice(suppliers)
        _, low, high = rng.choices(_END_BANDS, weights=weights)[0]
        end_date = today + timedelta(days=rng.randint(low, high))
        term_days = rng.choice((365, 730, 1095, 1460))

        contract = session.scalar(select(Contract).where(Contract.contract_id == contract_id))
        if contract is None:
            contract = Contract(contract_id=contract_id)
            session.add(contract)
        contract.title = f"{supplier.name.split()[0]} {rng.choice(_CATEGORIES[category])}"
        contract.category = category
        contract.supplier_id = supplier.id
        # ~8% without a procurement owner (exercises the shared-mailbox fallback).
        contract.procurement_owner_id = None if rng.random() < 0.08 else rng.choice(procurement).id
        contract.business_owner_id = None if rng.random() < 0.10 else rng.choice(business).id
        contract.end_date = end_date
        contract.start_date = end_date - timedelta(days=term_days)
        contract.contract_value = (
            None if rng.random() < 0.05 else Decimal(rng.randrange(5_000, 2_000_000, 500)).quantize(Decimal("0.01"))
        )
        contract.currency = rng.choice(_CURRENCIES)
        contract.renewal_type = rng.choice(list(RenewalType))
        contract.notice_period_days = rng.choice(_NOTICE_DAYS)
        # Mostly Active, some still New or In-progress (expired ones show Expired regardless).
        contract.lifecycle_status = status_rng.choices(
            (LifecycleStatus.NEW, LifecycleStatus.IN_PROGRESS, LifecycleStatus.ACTIVE), weights=(15, 20, 65)
        )[0]
        if n % 40 == 0:  # a few Terminated samples: NS-CON-2040, 2080, 2120, 2160, 2200
            contract.lifecycle_status = LifecycleStatus.TERMINATED
        contract.status_changed_on = None

    session.flush()
    return BULK_COUNT


def main() -> None:
    from app.db.session import SessionLocal  # imported here so the module is importable without a DB

    today = date.today()
    with SessionLocal() as session, session.begin():
        count = seed_bulk(session, today)
    print(
        f"Upserted {count} bulk contracts (NS-CON-{FIRST_NUMBER}..NS-CON-{FIRST_NUMBER + BULK_COUNT - 1}) "
        f"across {len(_SUPPLIER_STEMS)} suppliers, dates relative to {today.isoformat()}."
    )


if __name__ == "__main__":
    main()
