"""Append-only audit trail of notable events (e.g. alert created, sent, fallback used).

No updated_at: audit rows are never modified through the application.
"""

from typing import Any

from sqlalchemy import ForeignKey, String
from sqlalchemy.dialects.postgresql import JSONB
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base, CreatedAtMixin


class AuditLog(CreatedAtMixin, Base):
    __tablename__ = "audit_logs"

    id: Mapped[int] = mapped_column(primary_key=True)
    event_type: Mapped[str] = mapped_column(String(64), index=True)
    # Who/what caused the event, e.g. "system:expiry-alert-job".
    actor: Mapped[str] = mapped_column(String(100))
    contract_db_id: Mapped[int | None] = mapped_column(
        ForeignKey("contracts.id", ondelete="RESTRICT"), index=True
    )
    alert_log_id: Mapped[int | None] = mapped_column(
        ForeignKey("alert_logs.id", ondelete="RESTRICT"), index=True
    )
    details: Mapped[dict[str, Any] | None] = mapped_column(JSONB)

    def __repr__(self) -> str:
        return f"<AuditLog id={self.id} event_type={self.event_type!r}>"
