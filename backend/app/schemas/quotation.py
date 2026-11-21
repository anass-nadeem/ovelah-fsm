from app.schemas.tenant import TenantInput
from app.schemas.vat import VATRate
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel
from enum import Enum


class QuotationStatus(str, Enum):
    DRAFT = "Draft"
    SUBMITTED = "Submitted"
    APPROVED = "Approved"
    REJECTED = "Rejected"
    INVOICED = "Invoiced"


class QuotationStatusUpdate(TenantInput):
    status: QuotationStatus
    
class QuotationItemCreate(TenantInput):
    item_id: int | None = None
    description: str
    qty: Decimal
    uom: str
    unit_rate: Decimal
    vat_rate: VATRate | None = None


class QuotationItemUpdate(TenantInput):
    item_id: int | None = None
    description: str
    qty: Decimal
    uom: str
    unit_rate: Decimal
    vat_rate: VATRate | None = None


class QuotationCreate(TenantInput):
    job_id: int | None = None

    quotation_date: date
    ntn_number: str | None = None
    pr_number: str | None = None

    customer_name: str
    branch_name: str

    customer_id: int | None = None
    branch_id: int | None = None

    assigned_by: str | None = None

    subject: str | None = None
    description: str | None = None

    items: list[QuotationItemCreate]

    payment_terms: str = "As per KFC Policy."
    validity: str = "15 Days."
    job_completion: str = "within 2-3 working days."


class QuotationUpdate(TenantInput):
    quotation_date: date
    ntn_number: str | None = None
    pr_number: str | None = None

    customer_name: str
    branch_name: str

    customer_id: int | None = None
    branch_id: int | None = None

    assigned_by: str | None = None

    subject: str | None = None
    description: str | None = None

    items: list[QuotationItemUpdate]

    payment_terms: str = "As per KFC Policy."
    validity: str = "15 Days."
    job_completion: str = "within 2-3 working days."

    # Required whenever an existing quotation is edited
    revision_description: str


class QuotationItemResponse(BaseModel):
    id: int
    sr_no: int
    item_id: int | None
    description: str
    qty: Decimal
    uom: str
    unit_rate: Decimal
    amount: Decimal
    vat_rate: Decimal | None = None


class QuotationRevisionResponse(BaseModel):
    id: int
    quotation_id: int
    revision_number: int
    description: str
    created_at: datetime


class QuotationResponse(BaseModel):
    id: int
    currency: str | None = None
    locale: str | None = None
    date_format: str | None = None
    net_amount: Decimal | None = None
    tax_amount: Decimal | None = None
    tax_label: str | None = None
    tax_mode: str = "none"
    time_zone: str | None = None
    vat_registration_number: str | None = None
    job_id: int | None

    reference_number: str
    date: date

    ntn_number: str | None
    pr_number: str | None

    customer_name: str
    branch_name: str
    customer_id: int | None
    branch_id: int | None
    assigned_by: str | None

    subject: str | None
    description: str | None

    total_amount: Decimal

    payment_terms: str
    validity: str
    job_completion: str

    status: str

    items: list[QuotationItemResponse]

    revisions: list[QuotationRevisionResponse] = []
