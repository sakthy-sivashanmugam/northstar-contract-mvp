from sqlalchemy.orm import Session

from app.models import UserRole
from app.repositories import lookups as repo
from app.schemas.lookups import LookupsResponse, OwnerOption, SupplierOption


def get_lookups(session: Session) -> LookupsResponse:
    return LookupsResponse(
        categories=repo.list_categories(session),
        procurement_owners=[
            OwnerOption.model_validate(u) for u in repo.list_assigned_procurement_owners(session)
        ],
        procurement_owner_options=[
            OwnerOption.model_validate(u)
            for u in repo.list_users_by_role(session, UserRole.PROCUREMENT_USER)
        ],
        business_owner_options=[
            OwnerOption.model_validate(u)
            for u in repo.list_users_by_role(session, UserRole.BUSINESS_OWNER)
        ],
        suppliers=[SupplierOption.model_validate(s) for s in repo.list_suppliers(session)],
    )
