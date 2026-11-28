"""Shared FastAPI dependencies."""

from collections.abc import Iterator
from datetime import date
from typing import Annotated

from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.security import decode_access_token
from app.db.session import get_session
from app.models import User
from app.repositories.users import get_user_by_id

_bearer = HTTPBearer(auto_error=False)


def get_db() -> Iterator[Session]:
    yield from get_session()


def get_today() -> date:
    """The business date for expiry calculations. Overridden in tests."""
    return date.today()


def _unauthorized() -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(_bearer)],
    db: Annotated[Session, Depends(get_db)],
) -> User:
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized()
    user_id = decode_access_token(credentials.credentials)
    if user_id is None:
        raise _unauthorized()
    user = get_user_by_id(db, user_id)
    if user is None:
        raise _unauthorized()
    return user


DbSession = Annotated[Session, Depends(get_db)]
Today = Annotated[date, Depends(get_today)]
CurrentUser = Annotated[User, Depends(get_current_user)]
