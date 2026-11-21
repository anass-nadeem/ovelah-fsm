"""Resolve company defaults and keep future documents independent of settings edits."""
from decimal import Decimal, ROUND_HALF_UP

from sqlalchemy import select

from app.models.company_settings import CompanySettings

CONTACT_FIELDS = ("company_name", "ntn_number", "address", "phone", "email")
CENT = Decimal("0.01")


def company_settings(db):
    return db.scalar(select(CompanySettings))


def snapshot_for_quotation(db):
    settings = company_settings(db)
    legacy_ies = db.info["company_id"] == 1
    options = dict(settings.document_settings or {}) if settings else {}
    options["company_name"] = db.info["company_name"]
    options["ies_layout"] = legacy_ies and not (settings and settings.custom_branding)
    options["ies_defaults"] = legacy_ies
    if settings:
        options.update({field: getattr(settings, field) for field in CONTACT_FIELDS})
        options["assets"] = dict(settings.brand_assets or {})
    return options


def quotation_defaults(snapshot, field):
    defaults = {
        "payment_terms": ("quote_payment_terms", "As per KFC Policy."),
        "validity": ("quote_validity", "15 Days."),
        "job_completion": ("job_completion", "within 2-3 working days."),
    }
    setting, legacy = defaults[field]
    return snapshot.get(setting) or (legacy if snapshot["ies_defaults"] else "")


def line_amount(qty, rate, snapshot):
    amount = qty * rate
    if snapshot and snapshot.get("tax_mode") in {"inclusive", "exclusive"}:
        return amount.quantize(CENT, rounding=ROUND_HALF_UP)
    return amount


def calculate_total(subtotal, snapshot):
    if not snapshot or snapshot.get("tax_mode") not in {"inclusive", "exclusive"}:
        return subtotal, snapshot
    rate = Decimal(snapshot.get("tax_rate", "0")) / 100
    inclusive = snapshot["tax_mode"] == "inclusive"
    raw_tax = subtotal - subtotal / (1 + rate) if inclusive else subtotal * rate
    tax = raw_tax.quantize(CENT, rounding=ROUND_HALF_UP)
    net = subtotal - tax if inclusive else subtotal
    return net + tax, {**snapshot, "net_amount": str(net), "tax_amount": str(tax)}
