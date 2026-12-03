from fastapi import HTTPException
from sqlalchemy import delete

from app.models.record_history import RecordHistory


def change_status(db, resource, record, status, comment):
    if status == record.status:
        return
    if not comment or not comment.strip():
        raise HTTPException(422, "A comment is required when changing status.")
    db.add(RecordHistory(resource=resource, record_id=record.id, action="status_changed",
                         comment=comment.strip(), old_status=record.status, new_status=status))
    record.status = status


def delete_history(db, resource, record_id):
    # SQLite may reuse a deleted business record's ID.
    db.execute(delete(RecordHistory).where(
        RecordHistory.resource == resource, RecordHistory.record_id == record_id,
    ))
