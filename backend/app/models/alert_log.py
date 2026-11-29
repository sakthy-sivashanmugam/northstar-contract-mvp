"""Record of an expiry alert for a contract.

The unique (contract_db_id, alert_type) constraint is the database-level
guarantee behind "alert only once per contract": the alert job may run any
number of times (including catch-up runs) and can never create a second
90-day alert for the same contract.

Settled decision: one logical 90-day alert per contract, with retryable
delivery state. A FAILED delivery is retried by updating this same row
(status, sent_at, error_message) on a later alert-job run; a second row for
the same (contract, alert_type) must never be created.
"""

from datetime import datetime
from enum import StrEnum
from typing import TYPE_CHECKING

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.base import Base, TimestampMixin

if TYPE_CHECKING:
    from app.models.contract import Contract


# Name of the "one alert per contract and type" constraint. The alert job uses it
# to recognise a conflict with a concurrent run; it must match the database.
ALERT_ONCE_CONSTRAINT = "uq_alert_logs_contract_alert_type"


class AlertType(StrEnum):
    EXPIRY_90_DAY = "EXPIRY_90_DAY"


class AlertStatus(StrEnum):
    PENDING = "PENDING"
    SENT = "SENT"
    FAILED = "FAILED"


class AlertLog(TimestampMixin, Base):
    __tablename__ = "alert_logs"
    __table_args__ = (
        UniqueConstraint("contract_db_id", "alert_type", name=ALERT_ONCE_CONSTRAINT),
    )

    id: Mapped[int] = mapped_column(primary_key=True)
    # FK to contracts.id (surrogate key), named to avoid confusion with the
    # business identifier contracts.contract_id. Indexed via the unique constraint.
    contract_db_id: Mapped[int] = mapped_column(ForeignKey("contracts.id", ondelete="RESTRICT"))
    alert_type: Mapped[AlertType] = mapped_column(
        Enum(AlertType, name="alert_type", native_enum=False, create_constraint=True, length=32)
    )
    status: Mapped[AlertStatus] = mapped_column(
        Enum(AlertStatus, name="alert_status", native_enum=False, create_constraint=True, length=16),
        default=AlertStatus.PENDING,
    )
    recipient_email: Mapped[str] = mapped_column(String(320))
    used_fallback: Mapped[bool] = mapped_column(Boolean, default=False)
    sent_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True))
    error_message: Mapped[str | None] = mapped_column(Text)

    contract: Mapped["Contract"] = relationship(back_populates="alert_logs")

    def __repr__(self) -> str:
        return (
            f"<AlertLog id={self.id} contract_db_id={self.contract_db_id} "
            f"type={self.alert_type} status={self.status}>"
        )
