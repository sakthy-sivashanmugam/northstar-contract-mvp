from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status

from app.api.deps import CurrentUser, DbSession, Today
from app.schemas.contracts import (
    ContractCreate,
    ContractDetail,
    ContractListResponse,
    ContractStatusUpdate,
    ExpirySummary,
)
from app.services.contract_status import ContractStatus
from app.services import contracts as contract_service
from app.services.expiry import ExpiryBucket, ExpiryStatus

router = APIRouter(prefix="/contracts", tags=["contracts"])

# Upper bound of PostgreSQL INTEGER ids; larger values are rejected with 422
# instead of overflowing in the database.
MAX_DB_INT = 2_147_483_647


def _check_range(name: str, low: date | None, high: date | None) -> None:
    if low and high and low > high:
        raise HTTPException(
            status_code=status.HTTP_422_UNPROCESSABLE_CONTENT,
            detail=f"{name}_from must be on or before {name}_to",
        )


# Declared before /{contract_pk} so the literal path is never treated as an id.
@router.get(
    "/expiry-summary",
    response_model=ExpirySummary,
    summary="Get portfolio expiry summary",
    description="Return contract counts by expiry bucket and status for the current business date.",
)
def get_expiry_summary(_user: CurrentUser, db: DbSession, today: Today) -> ExpirySummary:
    return contract_service.expiry_summary(db, today)


@router.get(
    "",
    response_model=ContractListResponse,
    summary="List contracts",
    description="Return a paginated, filterable contract list ordered by soonest expiry.",
)
def list_contracts(
    _user: CurrentUser,
    db: DbSession,
    today: Today,
    page: Annotated[int, Query(ge=1)] = 1,
    page_size: Annotated[int, Query(ge=1, le=100)] = 20,
    search: Annotated[
        str | None, Query(max_length=100, description="Contract ID or supplier name (partial, case-insensitive)")
    ] = None,
    status_: Annotated[ExpiryStatus | None, Query(alias="status")] = None,
    bucket: ExpiryBucket | None = None,
    contract_status: Annotated[
        ContractStatus | None,
        Query(description="New / In-progress / Active / Terminated (stored) or Expired (end date passed)"),
    ] = None,
    category: Annotated[str | None, Query(max_length=100)] = None,
    procurement_owner_id: Annotated[int | None, Query(ge=1, le=MAX_DB_INT)] = None,
    start_date_from: date | None = None,
    start_date_to: date | None = None,
    end_date_from: date | None = None,
    end_date_to: date | None = None,
) -> ContractListResponse:
    _check_range("start_date", start_date_from, start_date_to)
    _check_range("end_date", end_date_from, end_date_to)
    params = contract_service.ContractListParams(
        page=page,
        page_size=page_size,
        search=search or None,
        status=status_,
        bucket=bucket,
        contract_status=contract_status,
        category=category or None,
        procurement_owner_id=procurement_owner_id,
        start_date_from=start_date_from,
        start_date_to=start_date_to,
        end_date_from=end_date_from,
        end_date_to=end_date_to,
    )
    return contract_service.list_contracts(db, params, today)


@router.post(
    "",
    response_model=ContractDetail,
    status_code=status.HTTP_201_CREATED,
    summary="Create a contract",
    description="Create a contract with a server-generated contract ID.",
    responses={
        status.HTTP_422_UNPROCESSABLE_CONTENT: {
            "description": "Input is invalid or a referenced supplier/owner does not exist.",
        },
    },
)
def create_contract(
    body: ContractCreate,
    _user: CurrentUser,
    db: DbSession,
    today: Today,
) -> ContractDetail:
    try:
        return contract_service.create_contract(db, body, today)
    except contract_service.ContractReferenceNotFound as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc


@router.get(
    "/{contract_pk}",
    response_model=ContractDetail,
    summary="Get contract details",
    responses={status.HTTP_404_NOT_FOUND: {"description": "Contract not found."}},
)
def get_contract(
    contract_pk: Annotated[int, Path(ge=1, le=MAX_DB_INT)],
    _user: CurrentUser,
    db: DbSession,
    today: Today,
) -> ContractDetail:
    detail = contract_service.get_contract_detail(db, contract_pk, today)
    if detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contract not found")
    return detail


@router.patch(
    "/{contract_pk}/status",
    response_model=ContractDetail,
    summary="Change a contract's status",
    description=(
        "Set New, In-progress, Active or Terminated (also after the end date, overriding Expired). "
        "Expired can be chosen only after the end date and restores the automatic status."
    ),
    responses={
        status.HTTP_404_NOT_FOUND: {"description": "Contract not found."},
        status.HTTP_422_UNPROCESSABLE_CONTENT: {"description": "Invalid status, or Expired before the end date."},
    },
)
def update_contract_status(
    contract_pk: Annotated[int, Path(ge=1, le=MAX_DB_INT)],
    body: ContractStatusUpdate,
    user: CurrentUser,
    db: DbSession,
    today: Today,
) -> ContractDetail:
    try:
        detail = contract_service.update_contract_status(db, contract_pk, body, user, today)
    except contract_service.InvalidStatusChange as exc:
        raise HTTPException(status_code=status.HTTP_422_UNPROCESSABLE_CONTENT, detail=str(exc)) from exc
    if detail is None:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Contract not found")
    return detail
