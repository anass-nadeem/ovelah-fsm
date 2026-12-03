from fastapi import HTTPException
from sqlalchemy import func, select

from app.models.item import Item
from app.models.invoice import Invoice, InvoiceItem
from app.models.record_history import RecordHistory


def catalogue_item(db, line):
    if line.item_id is not None:
        selected = db.get(Item, line.item_id)
        if selected is None:
            raise HTTPException(422, "The selected catalogue item no longer exists. Choose it again.")
        if (selected.description.strip().casefold(), selected.uom.strip().casefold()) == (
            line.description.casefold(), line.uom.casefold()
        ):
            return selected.id
    item = db.scalar(select(Item).where(
        func.lower(func.trim(Item.description)) == line.description.lower(),
        func.lower(func.trim(Item.uom)) == line.uom.lower(),
    ).order_by(Item.id))
    if item is None:
        item = Item(description=line.description, uom=line.uom, default_rate=line.unit_rate)
        db.add(item)
        db.flush()
    # Reusing a description must not silently change its catalogue price or active state.
    return item.id


def sync_invoice(db, quotation, revision_number, comment):
    invoice = db.scalar(select(Invoice).where(Invoice.quotation_id == quotation.id))
    if invoice is None:
        return
    previous_total = invoice.total_amount
    for field in ("customer_name", "branch_name", "customer_id", "branch_id", "assigned_by",
                  "pr_number", "subject", "payment_terms", "total_amount"):
        setattr(invoice, field, getattr(quotation, field))
    invoice.items.clear()
    invoice.items.extend(InvoiceItem(**{field: getattr(item, field) for field in (
        "sr_no", "description", "qty", "uom", "unit_rate", "amount",
    )}) for item in quotation.items)
    db.add(RecordHistory(
        resource="invoices", record_id=invoice.id, action="quotation_updated",
        comment=f"Updated because quotation {quotation.reference_number} was updated "
                f"(revision {revision_number}): {comment}\n"
                f"Total: {previous_total:.2f} → {quotation.total_amount:.2f}. "
                f"Payment status remains {invoice.status}.",
    ))
