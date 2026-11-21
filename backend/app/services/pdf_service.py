"""
Quotation & Invoice PDF generation service.

This renders the quotation as HTML/CSS (via Jinja2) and converts it
to PDF using WeasyPrint - a browser-grade layout engine, the same
family of engine used by Word/Chrome's own PDF export. This was
switched from the earlier reportlab-based approach specifically to
fix a text-selection bug: reportlab draws PDFs by placing raw glyphs
at exact coordinates with no real document structure, which caused
some PDF viewers (Edge/Chrome's built-in viewer in particular) to
mis-group table rows during click-drag text selection. WeasyPrint's
HTML/CSS-based rendering produces much more conventional per-row/
per-cell text runs, which selects cleanly - closer to a PDF exported
from Word.

Two ways WeasyPrint can run, tried in order:

1. As a Python library (`import weasyprint`) - works if WeasyPrint
   and its native dependencies (Pango/Cairo) are installed in this
   Python environment. Easy on Linux/Mac; on Windows this needs a
   GTK runtime installed separately.

2. As the official standalone Windows executable (no GTK/Python
   dependency install needed at all) - just download the .exe from
   WeasyPrint's GitHub releases and drop it in `backend/bin/`
   (see WEASYPRINT_EXE_CANDIDATES below), or point the
   WEASYPRINT_EXE_PATH environment variable at it directly. This is
   the recommended path for a plain Windows machine.

If neither is available, PDF generation raises a clear error instead
of failing silently.
"""

import os
import re
import shutil
import subprocess
import tempfile
from base64 import b64encode
from datetime import date, datetime
from decimal import Decimal
from io import BytesIO
from pathlib import Path
from zoneinfo import ZoneInfo

from jinja2 import Environment, FileSystemLoader, select_autoescape

from sqlalchemy import select
from sqlalchemy.orm import object_session
from app.models.company_settings import CompanySettings
from app.models.quotation import Quotation
from app.models.invoice import Invoice
from app.services import brand_assets
from app.services.document_settings import vat_line

BACKEND_DIR = Path(__file__).resolve().parent.parent.parent
APP_DIR = BACKEND_DIR / "app"
ASSETS_DIR = APP_DIR / "assets"
TEMPLATES_DIR = APP_DIR / "templates"

HEADER_LOGO_PATH = ASSETS_DIR / "header_logo.png"
FOOTER_BAR_PATH = ASSETS_DIR / "footer_bar.png"
SIGNATURE_PATH = ASSETS_DIR / "signature.png"
STAMP_PATH = ASSETS_DIR / "stamp.png"

# Where to look for the standalone WeasyPrint executable, in order.
# Drop the downloaded .exe at backend/bin/weasyprint.exe and it will
# be picked up automatically - no other configuration needed.
WEASYPRINT_EXE_CANDIDATES = [
    BACKEND_DIR / "bin" / "weasyprint.exe",
    BACKEND_DIR / "bin" / "weasyprint",
]

# ---------------------------------------------------------
# Brand constants (from the real letterhead).
# Move these into Company Settings once that module is wired up.
# ---------------------------------------------------------

NTN_NUMBER = "I299711-2"
SERVICE_MANAGER_NAME = "Abdullah Nadeem"

_jinja_env = Environment(
    loader=FileSystemLoader(str(TEMPLATES_DIR)),
    autoescape=select_autoescape(["html"]),
)


def _fmt_amount(value, locale=None, precision=2) -> str:
    value = Decimal(value or 0)
    formatted = f"{value:,.{precision}f}"
    if locale == "de-DE":
        return formatted.translate(str.maketrans(",.", ".,"))
    if locale == "fr-FR":
        return formatted.translate(str.maketrans(",.", "\u202f,"))
    return formatted


def _fmt_qty(value) -> str:
    value = Decimal(value or 0)
    if value == value.to_integral_value():
        return str(int(value))
    return str(value.normalize())


def _fmt_date(value, date_format=None) -> str:
    pattern = {"mdy": "%m/%d/%Y", "iso": "%Y-%m-%d"}.get(date_format, "%d/%m/%Y")
    try:
        return value.strftime(pattern)
    except AttributeError:
        return str(value)


def _fmt_date_for_filename(value) -> str:
    # Same date, but dash-separated instead of slash-separated -
    # slashes aren't safe inside a filename.
    try:
        return value.strftime("%d-%m-%Y")
    except AttributeError:
        return str(value)


_FILENAME_UNSAFE_CHARS = re.compile(r'[\\/:*?"<>|]')


def _sanitize_filename_part(value, fallback: str = "NA") -> str:
    """
    One segment of a " - "-joined download filename. Strips
    characters that aren't safe in a filename (a quotation reference
    number like "IES/QT/1002" has slashes in it, for example),
    collapses stray whitespace, and falls back to a placeholder
    instead of leaving a blank segment when the field is empty.
    """

    text = str(value or "").strip()
    text = _FILENAME_UNSAFE_CHARS.sub("-", text)
    text = re.sub(r"\s+", " ", text).strip()

    return text or fallback


def build_quotation_filename(quotation: Quotation) -> str:
    parts = [
        _sanitize_filename_part(quotation.pr_number, "No-PR"),
        _sanitize_filename_part(quotation.reference_number, "No-Ref"),
        _sanitize_filename_part(quotation.branch_name, "No-Location"),
        _sanitize_filename_part(quotation.subject, "No-Subject"),
        _fmt_date_for_filename(quotation.date),
    ]

    return " - ".join(parts) + ".pdf"


def build_invoice_filename(invoice: Invoice) -> str:
    parts = [
        _sanitize_filename_part(invoice.pr_number, "No-PR"),
        _sanitize_filename_part(invoice.invoice_number, "No-Invoice"),
        _sanitize_filename_part(invoice.branch_name, "No-Location"),
        _sanitize_filename_part(invoice.subject, "No-Subject"),
    ]

    return " - ".join(parts) + ".pdf"


def _file_uri(path: Path) -> str:
    """Absolute file:// URI, works cross-platform (incl. Windows drive letters)."""
    return path.resolve().as_uri()


def _letterhead(document):
    snapshot = document.document_snapshot
    if snapshot is not None or document.company_id == 1:
        snapshot = snapshot or {"ies_layout": True}
        is_ies = document.company_id == 1
        ies_layout = is_ies and snapshot.get("ies_layout")
        assets = snapshot.get("assets", {})

        def asset(kind, fallback=None):
            data = brand_assets.read(document.company_id, assets.get(kind))
            if data is not None:
                return "data:image/png;base64," + b64encode(data).decode("ascii")
            return _file_uri(fallback) if is_ies and fallback and fallback.is_file() else None

        return {
            "company_name": snapshot.get("company_name"),
            "ies_layout": ies_layout,
            "ntn_number": snapshot.get("ntn_number") or (NTN_NUMBER if ies_layout else None),
            "service_manager_name": snapshot.get("signatory") or (SERVICE_MANAGER_NAME if ies_layout else None),
            "header_logo_uri": asset("letterhead", HEADER_LOGO_PATH if ies_layout and "logo" not in assets else None),
            "company_logo_uri": asset("logo"),
            "footer_bar_uri": _file_uri(FOOTER_BAR_PATH) if ies_layout and FOOTER_BAR_PATH.is_file() else None,
            "signature_uri": asset("signature", SIGNATURE_PATH if ies_layout else None),
            "stamp_uri": asset("stamp", STAMP_PATH if ies_layout else None),
            "address": None if ies_layout else snapshot.get("address"),
            "email": None if ies_layout else snapshot.get("email"),
            "phone": None if ies_layout else snapshot.get("phone"),
            "primary_colour": snapshot.get("primary_colour"),
            "secondary_colour": snapshot.get("secondary_colour"),
        }
    db = object_session(document)
    settings = db.scalar(select(CompanySettings).where(CompanySettings.company_id == document.company_id))
    return dict(company_name=settings.company_name if settings else db.info["company_code"],
                ntn_number=settings.ntn_number if settings else None)


def _totals(document):
    snapshot = document.document_snapshot or {}
    locale = document.locale

    def money(value):
        amount = _fmt_amount(value, locale)
        return f"{document.currency} {amount}" if document.currency else amount

    net = snapshot.get("net_amount")
    return dict(total_amount_display=money(document.total_amount),
                net_amount_display=money(net) if net is not None else None,
                tax_amount_display=money(snapshot["tax_amount"]) if net is not None else None,
                vat_registration_number=document.vat_registration_number,
                tax_description="VAT total" if document.vat_registration_number
                else f"{snapshot.get('tax_label', 'Tax')} ({snapshot.get('tax_rate', '0')}%)")


def _priced_lines(document):
    for item in document.items:
        unit_rate, amount = item.unit_rate, item.amount
        rate_label, precision = None, 2
        if document.vat_registration_number:
            rate, amount, _ = vat_line(item, document.document_snapshot)
            rate_label = _fmt_qty(rate) + "%"
            if document.tax_mode == "inclusive" and rate:
                unit_rate /= 1 + rate / 100
                precision = 4
        yield {
            "sr_no": item.sr_no,
            "description": item.description,
            "qty_display": _fmt_qty(item.qty),
            "uom": item.uom,
            "unit_rate_display": _fmt_amount(unit_rate, document.locale, precision),
            "amount_display": _fmt_amount(amount, document.locale),
            "vat_rate_display": rate_label,
        }


def _render_quotation_html(quotation: Quotation) -> str:
    template = _jinja_env.get_template("quotation.html")

        # Defaults to shown (True) when there's no linked customer to
    # check yet - matches the behavior every quotation already had
    # before this setting existed, so nothing changes for records
    # that predate the customer link.
    show_pr_number = (
        quotation.customer.requires_pr_number
        if quotation.customer is not None
        else True
    )

    return template.render(
        **_letterhead(quotation),
        document_title="Quotation",
        document_number_label="Reference Number",
        document_number=quotation.reference_number,
        document_date=_fmt_date(quotation.date, quotation.date_format),
        customer_name=quotation.customer_name,
        branch_name=quotation.branch_name,
        assigned_by=quotation.assigned_by,
        pr_number=quotation.pr_number,
        show_pr_number=show_pr_number,
        subject=quotation.subject,
        items=list(_priced_lines(quotation)),
        **_totals(quotation),
        payment_terms=quotation.payment_terms,
        validity=quotation.validity,
        job_completion=quotation.job_completion,
    )


def _render_invoice_html(invoice: Invoice) -> str:
    template = _jinja_env.get_template("invoice.html")

    show_pr_number = (
        invoice.customer.requires_pr_number
        if invoice.customer is not None
        else True
    )

    title = "Invoice"
    if invoice.vat_registration_number:
        title = "Draft VAT Invoice" if invoice.status == "Draft" else "VAT Invoice"
    return template.render(
        **_letterhead(invoice),
        document_title=title,
        document_number_label="Invoice Number",
        document_number=invoice.invoice_number,
        document_date=_fmt_date(invoice.invoice_date, invoice.date_format),
        tax_point=_fmt_date(invoice.tax_point, invoice.date_format) if invoice.tax_point else None,
        customer_name=invoice.customer_name,
        customer_address=invoice.customer_address,
        branch_name=invoice.branch_name,
        assigned_by=invoice.assigned_by,
        pr_number=invoice.pr_number,
        show_pr_number=show_pr_number,
        subject=invoice.subject,
        items=list(_priced_lines(invoice)),
        **_totals(invoice),
        payment_terms=invoice.payment_terms,
        validity=None,
        job_completion=None,
    )


def _render_receiving_html(invoice: Invoice) -> str:
    """
    The "Receiving" slip is a much simpler document than the
    quotation/invoice: just proof that a given branch received the
    work described on a PR, with no pricing on it at all. It reuses
    the invoice's branch, PR number, date, and item descriptions/
    quantities - deliberately nothing else (no customer name, no
    NTN, no rates).
    """

    template = _jinja_env.get_template("receiving.html")

    items = [
        {
            "sr_no": item.sr_no,
            "description": item.description,
            "qty_display": _fmt_qty(item.qty),
        }
        for item in invoice.items
    ]

    return template.render(
        **_letterhead(invoice),
        document_date=_fmt_date(datetime.now(ZoneInfo(invoice.time_zone)).date() if invoice.time_zone else date.today(),
                                invoice.date_format),
        branch_name=invoice.branch_name,
        pr_number=invoice.pr_number,
        items=items,
    )


def _find_weasyprint_executable() -> str | None:
    for candidate in WEASYPRINT_EXE_CANDIDATES:
        if candidate.exists():
            return str(candidate)

    env_path = os.environ.get("WEASYPRINT_EXE_PATH")
    if env_path and Path(env_path).exists():
        return env_path

    # Last resort: is "weasyprint" on PATH at all (e.g. installed via
    # pip's console-script entry point)?
    found = shutil.which("weasyprint")
    if found:
        return found

    return None


def _render_via_executable(html: str) -> bytes:
    exe = _find_weasyprint_executable()
    if not exe:
        raise RuntimeError(
            "WeasyPrint is not available: no Python library import "
            "worked, and no standalone executable was found. Download "
            "it from https://github.com/Kozea/WeasyPrint/releases and "
            "place it at backend/bin/weasyprint.exe (or set the "
            "WEASYPRINT_EXE_PATH environment variable to its path)."
        )

    with tempfile.TemporaryDirectory() as tmp_dir:
        html_path = Path(tmp_dir) / "document.html"
        pdf_path = Path(tmp_dir) / "document.pdf"
        html_path.write_text(html, encoding="utf-8")

        result = subprocess.run(
            [exe, "--pdf-tags", str(html_path), str(pdf_path)],
            capture_output=True,
            timeout=60,
        )

        if result.returncode != 0 or not pdf_path.exists():
            raise RuntimeError(
                "WeasyPrint executable failed to generate the PDF: "
                + result.stderr.decode("utf-8", errors="replace")
            )

        return pdf_path.read_bytes()


def _render_pdf_bytes(html: str) -> bytes:
    try:
        import weasyprint

        # pdf_tags=True embeds a real structure tree (/StructTreeRoot
        # with actual /Table, /TR, /TD tags) instead of leaving PDF
        # viewers to guess table structure from raw glyph coordinates.
        # This is the same mechanism a Word-exported PDF uses, and is
        # what actually fixes cross-row text-selection bugs in Edge/
        # Chrome - the earlier switch from reportlab to WeasyPrint
        # alone wasn't enough without this flag.
        return weasyprint.HTML(string=html).write_pdf(pdf_tags=True)
    except (ImportError, OSError):
        # ImportError: the weasyprint package itself isn't installed.
        # OSError: weasyprint is installed but its native Pango/Cairo/
        # GObject libraries aren't found on this machine (the common
        # case on a plain Windows install without GTK) - this is the
        # actual exception WeasyPrint raises in that situation, e.g.
        # "OSError: cannot load library 'gobject-2.0-0'".
        # Either way, fall back to the standalone executable, which
        # bundles everything it needs and requires no GTK install.
        return _render_via_executable(html)


def generate_quotation_pdf(quotation: Quotation) -> BytesIO:
    html = _render_quotation_html(quotation)
    pdf_bytes = _render_pdf_bytes(html)
    return BytesIO(pdf_bytes)


def generate_invoice_pdf(invoice: Invoice) -> BytesIO:
    html = _render_invoice_html(invoice)
    pdf_bytes = _render_pdf_bytes(html)
    return BytesIO(pdf_bytes)


def generate_receiving_pdf(invoice: Invoice) -> BytesIO:
    html = _render_receiving_html(invoice)
    pdf_bytes = _render_pdf_bytes(html)
    return BytesIO(pdf_bytes)
