from decimal import Decimal


class DocumentPresentation:
    """Public display fields derived from the private document snapshot."""

    @property
    def currency(self) -> str | None:
        return (self.document_snapshot or {}).get("currency")

    @property
    def date_format(self) -> str | None:
        return (self.document_snapshot or {}).get("date_format")

    @property
    def locale(self) -> str | None:
        return (self.document_snapshot or {}).get("locale")

    @property
    def tax_amount(self) -> Decimal | None:
        value = (self.document_snapshot or {}).get("tax_amount")
        return Decimal(value) if value is not None else None

    @property
    def net_amount(self) -> Decimal | None:
        value = (self.document_snapshot or {}).get("net_amount")
        return Decimal(value) if value is not None else None

    @property
    def tax_label(self) -> str | None:
        return (self.document_snapshot or {}).get("tax_label")

    @property
    def tax_mode(self) -> str:
        return (self.document_snapshot or {}).get("tax_mode", "none")

    @property
    def time_zone(self) -> str | None:
        return (self.document_snapshot or {}).get("time_zone")

    @property
    def vat_registration_number(self) -> str | None:
        return (self.document_snapshot or {}).get("vat_registration_number")
