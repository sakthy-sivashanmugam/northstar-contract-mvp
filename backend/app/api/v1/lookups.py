from fastapi import APIRouter

from app.api.deps import CurrentUser, DbSession
from app.schemas.lookups import LookupsResponse
from app.services.lookups import get_lookups

router = APIRouter(prefix="/lookups", tags=["lookups"])


@router.get("", response_model=LookupsResponse)
def read_lookups(_user: CurrentUser, db: DbSession) -> LookupsResponse:
    return get_lookups(db)
