from datetime import date
from typing import Annotated

from fastapi import APIRouter, HTTPException, Path, Query, status

from app.api.deps import CurrentUser, DbSession, Today
from app.schemas.contracts import ContractDetail, ContractListResponse, ExpirySummary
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
@router.get("/expiry-summary", response_model=ExpirySummary)
def get_expiry_summary(_user: CurrentUser, db: DbSession, today: Today) -> ExpirySummary:
    return contract_service.expiry_summary(db, today)


@router.get("", response_model=ContractListResponse)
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
        category=category or None,
        procurement_owner_id=procurement_owner_id,
        start_date_from=start_date_from,
        start_date_to=start_date_to,
        end_date_from=end_date_from,
        end_date_to=end_date_to,
    )
    return contract_service.list_contracts(db, params, today)


@router.get("/{contract_pk}", response_model=ContractDetail)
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
