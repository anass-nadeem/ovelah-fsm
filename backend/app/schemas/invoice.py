from app.schemas.tenant import TenantInput
from app.schemas.vat import VATRate
from datetime import date, datetime
from decimal import Decimal

from pydantic import BaseModel, Field
from enum import Enum


class InvoiceStatus(str, Enum):
    DRAFT = "Draft"
    SENT = "Sent"
    PAID = "Paid"


class InvoiceStatusUpdate(TenantInput):
    status: InvoiceStatus


class InvoiceCreate(TenantInput):
    """
    Everything except the invoice date is copied straight from the
    source quotation (customer, branch, PR number, subject, items,
    amounts, payment terms) - the invoice is a snapshot of an
    Approved quotation, not a form the user fills in from scratch.
    """

    quotation_id: int
    invoice_date: date
    tax_point: date | None = None
    customer_address: str | None = Field(default=None, max_length=500)


class InvoiceItemInput(TenantInput):
    description: str
    qty: Decimal
    uom: str
    unit_rate: Decimal
    vat_rate: VATRate | None = None


class InvoiceUpdate(TenantInput):
    """
    Full edit of an already-created invoice - corrects mistakes made
    when it was generated (wrong date, a typo carried over from the
    quotation, a line item that needs adjusting) without touching the
    source quotation.
    """

    invoice_date: date
    tax_point: date | None = None
    customer_address: str | None = Field(default=None, max_length=500)

    customer_name: str
    branch_name: str
    customer_id: int | None = None
    branch_id: int | None = None
    assigned_by: str | None
    pr_number: str | None
    subject: str | None

    payment_terms: str

    items: list[InvoiceItemInput]


class InvoiceItemResponse(BaseModel):
    id: int
    sr_no: int
    description: str
    qty: Decimal
    uom: str
    unit_rate: Decimal
    amount: Decimal
    vat_rate: Decimal | None = None


class InvoiceResponse(BaseModel):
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
    tax_point: date | None = None
    customer_address: str | None = None
    quotation_id: int

    invoice_number: str
    invoice_date: date

    customer_name: str
    branch_name: str
    assigned_by: str | None
    pr_number: str | None
    subject: str | None

    total_amount: Decimal
    payment_terms: str

    status: str

    items: list[InvoiceItemResponse]

    created_at: datetime
