"""Adopt both original IES databases and the partial company schema."""
import re
from pathlib import Path

import sqlalchemy as sa
from alembic import op

revision = "0001_company_ownership"
down_revision = None
branch_labels = depends_on = None

# Each pair is a business reference that must belong to the same company.
LINKS = {
    "customers": {}, "items": {}, "company_settings": {}, "assets": {},
    "expenses": {}, "credits": {}, "branches": {"customer_id": "customers"},
    "jobs": {"branch_id": "branches"},
    "quotations": {"job_id": "jobs", "customer_id": "customers", "branch_id": "branches"},
    "quotation_items": {"quotation_id": "quotations", "item_id": "items"},
    "quotation_revisions": {"quotation_id": "quotations"},
    "invoices": {"quotation_id": "quotations", "customer_id": "customers", "branch_id": "branches"},
    "invoice_items": {"invoice_id": "invoices"}, "payments": {"invoice_id": "invoices"},
    "documents": {"job_id": "jobs"},
}
NUMBERS = {"jobs": "job_number", "quotations": "reference_number", "invoices": "invoice_number"}


def columns(db, table):
    return {c["name"] for c in sa.inspect(db).get_columns(table)}


def broken_links(db):
    # Constraint numbers change when SQLite rebuilds a table.
    return {(table, row, parent) for table, row, parent, _ in db.exec_driver_sql("PRAGMA foreign_key_check")}


def upgrade():
    db = op.get_bind()
    sql = db.exec_driver_sql
    before = broken_links(db)
    if sql("SELECT count(*) FROM sqlite_master WHERE type='trigger'").scalar():
        raise RuntimeError("Review existing triggers before rebuilding SQLite tables.")

    # Immutable DDL of the original application also bootstraps empty databases.
    for statement in Path(__file__).with_name("legacy.sql").read_text().split(";"):
        if statement.strip():
            sql(statement)
    sql("CREATE TABLE IF NOT EXISTS companies (id INTEGER PRIMARY KEY, name VARCHAR NOT NULL)")
    existing = sql("SELECT id, name FROM companies").all()
    if existing and existing not in ([(1, "IES")], [(1, "Infinity Engineering Solutions")]):
        raise RuntimeError("Additional or unrecognized companies exist; ownership needs explicit mapping.")
    if not existing:
        sql("INSERT INTO companies(id,name) VALUES (1,'Infinity Engineering Solutions')")
    op.add_column("companies", sa.Column("credentials", sa.String()))
    with op.batch_alter_table("companies") as batch:
        batch.add_column(sa.Column("code", sa.String(24), nullable=False, server_default="IES"))
        batch.create_unique_constraint("uq_company_code", ["code"])
    sql("""CREATE TABLE IF NOT EXISTS company_sequences (
        company_id INTEGER NOT NULL REFERENCES companies(id), document_type VARCHAR NOT NULL,
        last_number INTEGER NOT NULL, PRIMARY KEY (company_id, document_type))""")
    if "requires_pr_number" not in columns(db, "customers"):
        sql("ALTER TABLE customers ADD COLUMN requires_pr_number BOOLEAN NOT NULL DEFAULT 1")

    for table, links in LINKS.items():
        names = columns(db, table)
        for field in links:
            if field not in names and field in ("customer_id", "branch_id") and table in ("quotations", "invoices"):
                sql(f"ALTER TABLE {table} ADD COLUMN {field} INTEGER")
        if "company_id" not in names:
            sql(f"ALTER TABLE {table} ADD COLUMN company_id INTEGER NOT NULL DEFAULT 1")
        elif sql(f"SELECT count(*) FROM {table} WHERE company_id IS NOT 1").scalar():
            raise RuntimeError(f"Unrecognized ownership in {table}; migration stopped.")
        count = sql(f"SELECT count(*) FROM {table}").scalar()
        inspector = sa.inspect(db)
        has_owner_fk = any(k["constrained_columns"] == ["company_id"] for k in inspector.get_foreign_keys(table))
        naming = {"uq": "uq_%(table_name)s_%(column_0_name)s"}
        with op.batch_alter_table(table, recreate="always", naming_convention=naming) as batch:
            batch.alter_column("company_id", existing_type=sa.Integer(), nullable=False, server_default=None)
            if not has_owner_fk:
                batch.create_foreign_key(f"fk_{table}_owner", "companies", ["company_id"], ["id"])
            batch.create_unique_constraint(f"uq_{table}_owner_id", ["company_id", "id"])
            if table == "company_settings":
                batch.create_unique_constraint("uq_settings_owner", ["company_id"])
            if table in NUMBERS:
                field = NUMBERS[table]
                batch.drop_constraint(f"uq_{table}_{field}", type_="unique")
                batch.create_unique_constraint(f"uq_{table}_owner_number", ["company_id", field])
            for field, parent in links.items():
                batch.create_foreign_key(f"fk_{table}_{field}_owner", parent,
                                         ["company_id", field], ["company_id", "id"])
        if sql(f"SELECT count(*) FROM {table}").scalar() != count:
            raise RuntimeError(f"Row count changed in {table}.")

    for kind, table, field, floor in (("quotation","quotations","reference_number",1000), ("job","jobs","job_number",0)):
        for value, in sql(f"SELECT {field} FROM {table}"):
            match = re.search(r"\d+", value.rsplit("/", 1)[-1])
            if match:
                floor = max(floor, int(match[0]))
        sql("""INSERT INTO company_sequences VALUES (1, ?, ?)
            ON CONFLICT(company_id,document_type) DO UPDATE SET last_number=max(last_number,excluded.last_number)""",
            (kind, floor))
    if broken_links(db) - before or sql("PRAGMA integrity_check").scalar() != "ok":
        raise RuntimeError("Database integrity changed during migration.")


def downgrade():
    raise RuntimeError("Restore the verified pre-upgrade backup to return to the single-company schema.")
