from datetime import timezone
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Invoice, Job, Quotation
from app.models.credit import Credit
from app.models.record_history import RecordHistory

router = APIRouter(prefix="/history", tags=["History"])
MODELS = {"quotations": Quotation, "invoices": Invoice, "jobs": Job, "credits": Credit}


@router.get("/{resource}/{record_id}")
def history(resource: Literal["quotations", "invoices", "jobs", "credits"], record_id: int,
            db: Session = Depends(get_db)):
    if not db.get(MODELS[resource], record_id):
        raise HTTPException(404, "Record not found.")
    rows = db.scalars(select(RecordHistory).where(
        RecordHistory.resource == resource, RecordHistory.record_id == record_id,
    ).order_by(RecordHistory.id.desc())).all()
    return [dict(id=row.id, action=row.action, comment=row.comment, old_status=row.old_status,
                 new_status=row.new_status, created_at=row.created_at.replace(tzinfo=timezone.utc))
            for row in rows]
