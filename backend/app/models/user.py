from enum import StrEnum

from sqlalchemy import Enum, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, TimestampMixin


class UserRole(StrEnum):
    PROCUREMENT_USER = "PROCUREMENT_USER"
    BUSINESS_OWNER = "BUSINESS_OWNER"


class User(TimestampMixin, Base):
    """A person who can own contracts (procurement or business side)."""

    __tablename__ = "users"

    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str] = mapped_column(String(200))
    email: Mapped[str] = mapped_column(String(320), unique=True)
    role: Mapped[UserRole] = mapped_column(
        Enum(UserRole, name="user_role", native_enum=False, create_constraint=True, length=32)
    )
    # bcrypt hash. NULL = the user cannot log in. Never exposed via the API.
    password_hash: Mapped[str | None] = mapped_column(String(255))

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email!r} role={self.role}>"
