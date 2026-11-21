from sqlalchemy.dialects.postgresql import insert as postgres_insert
from sqlalchemy.dialects.sqlite import insert as sqlite_insert

from app.models.company import CompanySequence


def next_number(db, kind, initial):
    """Reserve a number atomically in the same transaction as the document."""
    table = CompanySequence.__table__
    insert = postgres_insert if db.get_bind().dialect.name == "postgresql" else sqlite_insert
    statement = insert(table).values(company_id=db.info["company_id"], document_type=kind,
                                     last_number=initial + 1)
    statement = statement.on_conflict_do_update(
        index_elements=[table.c.company_id, table.c.document_type],
        set_={"last_number": table.c.last_number + 1},
    ).returning(table.c.last_number)
    return db.scalar(statement)
