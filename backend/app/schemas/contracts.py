from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models import AlertStatus, AlertType, RenewalType
from app.services.contract_status import ContractStatus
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
    # New / In-progress / Active as set by users; Expired once the end date has passed.
    status: ContractStatus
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
    # Statuses a user may choose today (Expired only once the end date has passed).
    allowed_statuses: list[ContractStatus]
    alert_history: list[AlertHistoryItem]
    created_at: datetime
    updated_at: datetime


class ContractCreate(BaseModel):
    title: str = Field(min_length=1, max_length=255)
    category: str = Field(min_length=1, max_length=100)
    supplier_id: int = Field(ge=1)
    start_date: date
    end_date: date
    currency: str = Field(pattern=r"^[A-Z]{3}$")
    renewal_type: RenewalType = RenewalType.MANUAL_RENEWAL
    notice_period_days: int = Field(ge=0)
    procurement_owner_id: int | None = Field(default=None, ge=1)
    business_owner_id: int | None = Field(default=None, ge=1)
    contract_value: Decimal | None = Field(default=None, ge=0, max_digits=14, decimal_places=2)

    @model_validator(mode="after")
    def validate_required_text(self) -> "ContractCreate":
        for field_name in ("title", "category"):
            value = getattr(self, field_name)
            if not value.strip():
                raise ValueError(f"{field_name} must not be blank")
            setattr(self, field_name, value.strip())
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        return self


class ContractStatusUpdate(BaseModel):
    """Any status; Expired only once the end date has passed (it restores the automatic status)."""

    status: ContractStatus


class ExpirySummary(BaseModel):
    expiring_0_30: int
    expiring_31_60: int
    expiring_61_90: int
    expired: int
    active: int
    total: int
    as_of: date
