from sqlalchemy.orm import Session

from app.repositories import lookups as repo
from app.schemas.lookups import LookupsResponse, OwnerOption


def get_lookups(session: Session) -> LookupsResponse:
    return LookupsResponse(
        categories=repo.list_categories(session),
        procurement_owners=[
            OwnerOption.model_validate(u) for u in repo.list_assigned_procurement_owners(session)
        ],
    )
