"""Read-side contract use cases: list, details and expiry summary.

Combines repository queries with the expiry rules in app.services.expiry.
Expiry status, bucket and notice-period warning are always computed by those
functions; nothing here re-implements a threshold.
"""

from collections import Counter
from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.models import Contract
from app.repositories import contracts as repo
from app.schemas.contracts import (
    AlertHistoryItem,
    ContractDetail,
    ContractListItem,
    ContractListResponse,
    ExpirySummary,
    SupplierRef,
    UserRef,
)
from app.services.expiry import (
    ExpiryBucket,
    ExpiryStatus,
    days_until_expiry,
    end_date_range_for_bucket,
    end_date_range_for_status,
    expiry_bucket,
    expiry_status,
    notice_period_warning,
)


@dataclass(frozen=True)
class ContractListParams:
    page: int = 1
    page_size: int = 20
    search: str | None = None
    status: ExpiryStatus | None = None
    bucket: ExpiryBucket | None = None
    category: str | None = None
    procurement_owner_id: int | None = None
    start_date_from: date | None = None
    start_date_to: date | None = None
    end_date_from: date | None = None
    end_date_to: date | None = None


def _list_item_fields(contract: Contract, today: date) -> dict[str, object]:
    return {
        "id": contract.id,
        "contract_id": contract.contract_id,
        "title": contract.title,
        "category": contract.category,
        "supplier": SupplierRef.model_validate(contract.supplier),
        "start_date": contract.start_date,
        "end_date": contract.end_date,
        "days_remaining": days_until_expiry(contract.end_date, today),
        "expiry_status": expiry_status(contract.end_date, today),
        "expiry_bucket": expiry_bucket(contract.end_date, today),
        "procurement_owner": (
            UserRef.model_validate(contract.procurement_owner) if contract.procurement_owner else None
        ),
        "has_notice_period_warning": notice_period_warning(contract.notice_period_days) is not None,
    }


def list_contracts(session: Session, params: ContractListParams, today: date) -> ContractListResponse:
    end_ranges: list[tuple[date | None, date | None]] = []
    if params.status is not None:
        end_ranges.append(end_date_range_for_status(params.status, today))
    if params.bucket is not None:
        end_ranges.append(end_date_range_for_bucket(params.bucket, today))
    if params.end_date_from or params.end_date_to:
        end_ranges.append((params.end_date_from, params.end_date_to))

    query = repo.ContractQuery(
        search=params.search,
        category=params.category,
        procurement_owner_id=params.procurement_owner_id,
        start_date_from=params.start_date_from,
        start_date_to=params.start_date_to,
        end_date_ranges=end_ranges,
    )
    rows, total = repo.list_contracts(
        session, query, offset=(params.page - 1) * params.page_size, limit=params.page_size
    )
    return ContractListResponse(
        items=[ContractListItem(**_list_item_fields(c, today)) for c in rows],
        total=total,
        page=params.page,
        page_size=params.page_size,
    )


def get_contract_detail(session: Session, contract_pk: int, today: date) -> ContractDetail | None:
    contract = repo.get_contract_with_details(session, contract_pk)
    if contract is None:
        return None
    history = sorted(contract.alert_logs, key=lambda a: (a.created_at, a.id))
    return ContractDetail(
        **_list_item_fields(contract, today),
        business_owner=UserRef.model_validate(contract.business_owner) if contract.business_owner else None,
        contract_value=contract.contract_value,
        currency=contract.currency,
        renewal_type=contract.renewal_type,
        notice_period_days=contract.notice_period_days,
        notice_period_warning=notice_period_warning(contract.notice_period_days),
        alert_history=[AlertHistoryItem.model_validate(a) for a in history],
        created_at=contract.created_at,
        updated_at=contract.updated_at,
    )


def expiry_summary(session: Session, today: date) -> ExpirySummary:
    """Counts per bucket / status, classified by the expiry service itself."""
    end_dates = repo.list_end_dates(session)
    statuses = Counter(expiry_status(d, today) for d in end_dates)
    buckets = Counter(b for d in end_dates if (b := expiry_bucket(d, today)) is not None)
    return ExpirySummary(
        expiring_0_30=buckets[ExpiryBucket.DAYS_0_30],
        expiring_31_60=buckets[ExpiryBucket.DAYS_31_60],
        expiring_61_90=buckets[ExpiryBucket.DAYS_61_90],
        expired=statuses[ExpiryStatus.EXPIRED],
        active=statuses[ExpiryStatus.ACTIVE],
        total=len(end_dates),
        as_of=today,
    )
