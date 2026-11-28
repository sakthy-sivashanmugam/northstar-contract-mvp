from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict

from app.models import AlertStatus, AlertType, RenewalType
from app.services.expiry import ExpiryBucket, ExpiryStatus


class _FromAttributes(BaseModel):
    model_config = ConfigDict(from_attributes=True)


class SupplierRef(_FromAttributes):
    id: int
    name: str


class UserRef(_FromAttributes):
    id: int
    full_name: str
    email: str


class ContractListItem(BaseModel):
    id: int
    contract_id: str
    title: str
    category: str
    supplier: SupplierRef
    start_date: date
    end_date: date
    days_remaining: int
    expiry_status: ExpiryStatus
    expiry_bucket: ExpiryBucket | None
    procurement_owner: UserRef | None
    has_notice_period_warning: bool


class ContractListResponse(BaseModel):
    items: list[ContractListItem]
    total: int
    page: int
    page_size: int


class AlertHistoryItem(_FromAttributes):
    id: int
    alert_type: AlertType
    status: AlertStatus
    recipient_email: str
    used_fallback: bool
    sent_at: datetime | None
    created_at: datetime
    updated_at: datetime


class ContractDetail(ContractListItem):
    business_owner: UserRef | None
    contract_value: Decimal | None
    currency: str
    renewal_type: RenewalType
    notice_period_days: int
    notice_period_warning: str | None
    alert_history: list[AlertHistoryItem]
    created_at: datetime
    updated_at: datetime


class ExpirySummary(BaseModel):
    expiring_0_30: int
    expiring_31_60: int
    expiring_61_90: int
    expired: int
    active: int
    total: int
    as_of: date
