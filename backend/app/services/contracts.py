"""Contract use cases: list, details, create, status change and expiry summary.

Combines repository queries with the expiry rules in app.services.expiry.
Expiry status, bucket and notice-period warning are always computed by those
functions; nothing here re-implements a threshold.
"""

from dataclasses import dataclass
from datetime import date

from sqlalchemy.orm import Session

from app.models import AuditLog, Contract, LifecycleStatus, User, UserRole
from app.repositories import contracts as repo
from app.schemas.contracts import (
    AlertHistoryItem,
    ContractCreate,
    ContractDetail,
    ContractListItem,
    ContractListResponse,
    ContractStatusUpdate,
    ExpirySummary,
    SupplierRef,
    UserRef,
)
from app.services.contract_status import (
    EXPIRY_TRACKED,
    MATCH_ALL,
    ContractStatus,
    StatusCriteria,
    allowed_statuses,
    can_set_expired,
    combine_criteria,
    contract_status,
    status_filter,
    tracks_expiry,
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
    contract_status: ContractStatus | None = None
    category: str | None = None
    procurement_owner_id: int | None = None
    start_date_from: date | None = None
    start_date_to: date | None = None
    end_date_from: date | None = None
    end_date_to: date | None = None


class ContractReferenceNotFound(Exception):
    pass


class InvalidStatusChange(Exception):
    """The requested status cannot be set on this contract."""


STATUS_CHANGED_EVENT = "contract_status_changed"


def _shown_status(contract: Contract, today: date) -> ContractStatus:
    return contract_status(contract.lifecycle_status, contract.end_date, today, contract.status_changed_on)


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
        "status": _shown_status(contract, today),
        "expiry_status": expiry_status(contract.end_date, today),
        # Terminated contracts are not heading for expiry, so they have no bucket.
        "expiry_bucket": (
            expiry_bucket(contract.end_date, today) if tracks_expiry(contract.lifecycle_status) else None
        ),
        "procurement_owner": (
            UserRef.model_validate(contract.procurement_owner) if contract.procurement_owner else None
        ),
        "has_notice_period_warning": notice_period_warning(contract.notice_period_days) is not None,
    }


def _list_query(params: ContractListParams, today: date) -> repo.ContractQuery | None:
    """Translate list filters into a repository query; None when the filters contradict each other."""
    end_ranges: list[tuple[date | None, date | None]] = []
    criteria: StatusCriteria | None = MATCH_ALL
    if params.status is ExpiryStatus.EXPIRED:
        # The Expired tab lists exactly the contracts shown as Expired.
        criteria = combine_criteria(criteria, status_filter(ContractStatus.EXPIRED))
    elif params.status is not None:
        end_ranges.append(end_date_range_for_status(params.status, today))
        criteria = combine_criteria(criteria, EXPIRY_TRACKED)
    if params.bucket is not None:
        end_ranges.append(end_date_range_for_bucket(params.bucket, today))
        criteria = criteria and combine_criteria(criteria, EXPIRY_TRACKED)
    if params.contract_status is not None:
        criteria = criteria and combine_criteria(criteria, status_filter(params.contract_status))
    if criteria is None:
        return None
    if params.end_date_from or params.end_date_to:
        end_ranges.append((params.end_date_from, params.end_date_to))
    return repo.ContractQuery(
        search=params.search,
        category=params.category,
        procurement_owner_id=params.procurement_owner_id,
        lifecycle_statuses=None if criteria.stored == MATCH_ALL.stored else criteria.stored,
        expired=criteria.expired,
        as_of=today,
        start_date_from=params.start_date_from,
        start_date_to=params.start_date_to,
        end_date_ranges=end_ranges,
    )


def list_contracts(session: Session, params: ContractListParams, today: date) -> ContractListResponse:
    query = _list_query(params, today)
    if query is None:
        return ContractListResponse(items=[], total=0, page=params.page, page_size=params.page_size)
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
        allowed_statuses=list(allowed_statuses(contract.end_date, today)),
        alert_history=[AlertHistoryItem.model_validate(a) for a in history],
        created_at=contract.created_at,
        updated_at=contract.updated_at,
    )


def _resolve_owner(
    session: Session, user_id: int | None, role: UserRole, label: str, role_label: str
) -> User | None:
    """The optional owner for `user_id`, checked to exist and to hold `role`."""
    if user_id is None:
        return None
    user = repo.get_user(session, user_id)
    if user is None:
        raise ContractReferenceNotFound(f"{label} not found")
    if user.role != role:
        raise ContractReferenceNotFound(f"{label} must be {role_label}")
    return user


def create_contract(session: Session, data: ContractCreate, today: date) -> ContractDetail:
    repo.lock_contract_id_generation(session)
    contract_id = repo.next_contract_identifier(session)
    supplier = repo.get_supplier(session, data.supplier_id)
    if supplier is None:
        raise ContractReferenceNotFound("Supplier not found")
    procurement_owner = _resolve_owner(
        session, data.procurement_owner_id, UserRole.PROCUREMENT_USER, "Procurement owner", "a procurement user"
    )
    business_owner = _resolve_owner(
        session, data.business_owner_id, UserRole.BUSINESS_OWNER, "Business owner", "a business owner"
    )

    contract = repo.add_contract(
        session,
        Contract(
            contract_id=contract_id,
            title=data.title,
            category=data.category,
            supplier_id=supplier.id,
            procurement_owner_id=procurement_owner.id if procurement_owner else None,
            business_owner_id=business_owner.id if business_owner else None,
            start_date=data.start_date,
            end_date=data.end_date,
            contract_value=data.contract_value,
            currency=data.currency,
            renewal_type=data.renewal_type,
            notice_period_days=data.notice_period_days,
        ),
    )
    session.commit()
    detail = get_contract_detail(session, contract.id, today)
    if detail is None:
        raise RuntimeError("Created contract could not be loaded")
    return detail


def update_contract_status(
    session: Session, contract_pk: int, data: ContractStatusUpdate, actor: User, today: date
) -> ContractDetail | None:
    """Set the contract's status as a user. None if the contract does not exist.

    New / In-progress / Active / Terminated are stored, with today's date, so a
    change made after the end date overrides the automatic Expired. Expired can
    only be chosen after the end date; it clears that override. Each change
    writes one append-only audit record; choosing the status already shown is a no-op.
    """
    contract = repo.get_contract_with_details(session, contract_pk)
    if contract is None:
        return None
    shown = _shown_status(contract, today)
    if data.status is ContractStatus.EXPIRED and not can_set_expired(contract.end_date, today):
        raise InvalidStatusChange("Expired can only be set after the contract's end date")
    if data.status is shown:
        return get_contract_detail(session, contract_pk, today)

    if data.status is ContractStatus.EXPIRED:
        # Back to the automatic status: drop the override (Terminated would otherwise persist).
        if contract.lifecycle_status is LifecycleStatus.TERMINATED:
            contract.lifecycle_status = LifecycleStatus.ACTIVE
        contract.status_changed_on = None
    else:
        contract.lifecycle_status = LifecycleStatus(data.status.value)
        contract.status_changed_on = today
    repo.add_audit_log(
        session,
        AuditLog(
            event_type=STATUS_CHANGED_EVENT,
            actor=f"user:{actor.id}",
            contract_db_id=contract.id,
            details={"from": shown.value, "to": data.status.value},
        ),
    )
    session.commit()
    return get_contract_detail(session, contract_pk, today)


def expiry_summary(session: Session, today: date) -> ExpirySummary:
    """Counts behind the tabs, using the same rules as the list filters (one SQL round trip)."""

    def tab(status: ExpiryStatus | None = None, bucket: ExpiryBucket | None = None) -> repo.ContractQuery:
        query = _list_query(ContractListParams(status=status, bucket=bucket), today)
        assert query is not None  # a single tab filter never contradicts itself
        return query

    counts = repo.count_contracts(
        session,
        {
            "expiring_0_30": tab(bucket=ExpiryBucket.DAYS_0_30),
            "expiring_31_60": tab(bucket=ExpiryBucket.DAYS_31_60),
            "expiring_61_90": tab(bucket=ExpiryBucket.DAYS_61_90),
            "expired": tab(status=ExpiryStatus.EXPIRED),
            "active": tab(status=ExpiryStatus.ACTIVE),
            "total": tab(),
        },
    )
    return ExpirySummary(**counts, as_of=today)
