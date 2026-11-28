from sqlalchemy.orm import Session

from app.core.security import verify_password
from app.models import User
from app.repositories.users import get_user_by_email


def authenticate(session: Session, email: str, password: str) -> User | None:
    """The user for valid credentials; None otherwise (unknown email and wrong
    password are indistinguishable to the caller)."""
    user = get_user_by_email(session, email)
    if not verify_password(password, user.password_hash if user else None):
        return None
    return user
