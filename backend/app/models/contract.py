"""Supplier contract.

Expiry status (Active / Expiring Soon / Expired) and the 0-30 / 31-60 / 61-90
bucket are deliberately NOT stored: they are derived from end_date and "today"
in the business-logic layer (see CLAUDE.md).

lifecycle_status (New / In-progress / Active / Terminated) IS stored: users
set it. The status shown to users is "Expired" once the end date has passed,
unless the contract was Terminated or a user set its status after the end date
(status_changed_on > end_date); see app.services.contract_status.
"""

from datetime import date
from decimal import Decimal
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import CheckConstraint, Date, Enum, ForeignKey, Integer, Numeric, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.alert_log import AlertLog
    from app.models.supplier import Supplier
    from app.models.user import User


class RenewalType(StrEnum):
    """Contract metadata only (settled decision). No renewal workflow or
    renewal business logic exists in the MVP; it is out of scope."""

    AUTO_RENEWAL = "AUTO_RENEWAL"
    MANUAL_RENEWAL = "MANUAL_RENEWAL"
    NO_RENEWAL = "NO_RENEWAL"


class LifecycleStatus(StrEnum):
    """User-maintained contract status. New contracts start as NEW."""

    NEW = "NEW"
    IN_PROGRESS = "IN_PROGRESS"
    ACTIVE = "ACTIVE"
    TERMINATED = "TERMINATED"


class Contract(TimestampMixin, Base):
    __tablename__ = "contracts"
    __table_args__ = (
        CheckConstraint("end_date >= start_date", name="valid_date_range"),
        CheckConstraint("notice_period_days >= 0", name="notice_period_non_negative"),
        CheckConstraint("contract_value IS NULL OR contract_value >= 0", name="value_non_negative"),
        CheckConstraint("currency ~ '^[A-Z]{3}$'", name="currency_iso_code"),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # Human-facing business identifier, e.g. "NS-CON-0001".
    contract_id: Mapped[str] = mapped_column(String(50), unique=True)
    title: Mapped[str] = mapped_column(String(255))
    category: Mapped[str] = mapped_column(String(100), index=True)

    supplier_id: Mapped[int] = mapped_column(
        ForeignKey("suppliers.id", ondelete="RESTRICT"), index=True
    )
    # Nullable: a missing procurement owner triggers the shared-mailbox fallback.
    procurement_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )
    business_owner_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"), index=True
    )

    start_date: Mapped[date] = mapped_column(Date)
    end_date: Mapped[date] = mapped_column(Date, index=True)

    contract_value: Mapped[Decimal | None] = mapped_column(Numeric(14, 2))
    currency: Mapped[str] = mapped_column(String(3))

    renewal_type: Mapped[RenewalType] = mapped_column(
        Enum(RenewalType, name="renewal_type", native_enum=False, create_constraint=True, length=32)
    )
    notice_period_days: Mapped[int] = mapped_column(Integer)
    lifecycle_status: Mapped[LifecycleStatus] = mapped_column(
        Enum(LifecycleStatus, name="lifecycle_status", native_enum=False, create_constraint=True, length=32),
        default=LifecycleStatus.NEW,
        server_default=LifecycleStatus.NEW.value,
        index=True,
    )
    # Business date of the last user status change; None if never changed by a user.
    status_changed_on: Mapped[date | None] = mapped_column(Date)

    supplier: Mapped["Supplier"] = relationship(back_populates="contracts")
    procurement_owner: Mapped["User | None"] = relationship(foreign_keys=[procurement_owner_id])
    business_owner: Mapped["User | None"] = relationship(foreign_keys=[business_owner_id])
    alert_logs: Mapped[list["AlertLog"]] = relationship(back_populates="contract")

    def __repr__(self) -> str:
        return f"<Contract id={self.id} contract_id={self.contract_id!r} end_date={self.end_date}>"
