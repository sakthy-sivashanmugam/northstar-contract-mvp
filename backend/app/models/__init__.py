"""Import every model so Base.metadata knows about all tables."""

from app.models.alert_log import AlertLog, AlertStatus, AlertType
from app.models.audit_log import AuditLog
from app.models.contract import Contract, LifecycleStatus, RenewalType
from app.models.supplier import Supplier
from app.models.user import User, UserRole

__all__ = [
    "AlertLog",
    "AlertStatus",
    "AlertType",
    "AuditLog",
    "Contract",
    "LifecycleStatus",
    "RenewalType",
    "Supplier",
    "User",
    "UserRole",
]
