"""Add optional per-line UK VAT rates while retaining historical totals."""
from alembic import op
import sqlalchemy as sa

revision = "0004_vat_line_rates"
down_revision = "0003_document_settings"
branch_labels = depends_on = None


def upgrade():
    for table in ("quotation_items", "invoice_items"):
        op.add_column(table, sa.Column("vat_rate", sa.Numeric(6, 3), nullable=True))


def downgrade():
    raise RuntimeError("Restore the verified pre-upgrade backup to retain historical VAT records.")
