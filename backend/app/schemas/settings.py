from decimal import Decimal
from typing import Annotated, Literal
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

from app.schemas.tenant import TenantInput
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, field_validator, model_validator

Colour = Annotated[str, StringConstraints(pattern=r"^#[0-9a-fA-F]{6}$")]
Prefix = Annotated[str, StringConstraints(pattern=r"^[A-Z0-9][A-Z0-9-]{0,15}$")]


class DocumentSettings(BaseModel):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    primary_colour: Colour | None = None
    secondary_colour: Colour | None = None
    signatory: str | None = Field(default=None, max_length=150)
    currency: str | None = Field(default=None, pattern=r"^[A-Z]{3}$")
    date_format: Literal["dmy", "mdy", "iso"] | None = None
    locale: Literal["en-PK", "en-GB", "en-US", "de-DE", "fr-FR"] | None = None
    time_zone: str | None = Field(default=None, min_length=1, max_length=80)
    vat_registration_number: str | None = Field(default=None, min_length=1, max_length=40)
    tax_mode: Literal["none", "inclusive", "exclusive"] = "none"
    tax_rate: Decimal = Field(default=Decimal(0), ge=0, le=100, decimal_places=3)
    tax_label: str = Field(default="Tax", min_length=1, max_length=32)
    quote_prefix: Prefix | None = None
    invoice_prefix: Prefix | None = None
    quote_payment_terms: str | None = Field(default=None, max_length=300)
    invoice_payment_terms: str | None = Field(default=None, max_length=300)
    quote_validity: str | None = Field(default=None, max_length=100)
    job_completion: str | None = Field(default=None, max_length=200)

    @field_validator("time_zone")
    @classmethod
    def validate_zone(cls, value):
        if value is not None:
            try:
                ZoneInfo(value)
            except (ZoneInfoNotFoundError, ValueError):
                raise ValueError("Use an IANA time zone such as Europe/London.") from None
        return value

class CompanySettingsUpdate(TenantInput):
    model_config = ConfigDict(extra="forbid", str_strip_whitespace=True)
    company_name: str | None = Field(default=None, min_length=1, max_length=200)
    ntn_number: str | None = Field(default=None, max_length=50)
    address: str | None = Field(default=None, max_length=500)
    phone: str | None = Field(default=None, max_length=100)
    email: str | None = Field(default=None, max_length=150)
    document_settings: DocumentSettings | None = None

    @model_validator(mode="after")
    def validate_company_name(self):
        if "company_name" in self.model_fields_set and self.company_name is None:
            raise ValueError("Company name is required.")
        return self


class CompanySettingsResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    company_name: str
    ntn_number: str | None
    address: str | None
    phone: str | None
    email: str | None
    document_settings: DocumentSettings | None = None
    brand_assets: list[str] = []
