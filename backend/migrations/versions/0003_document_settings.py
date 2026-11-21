"""Add tenant settings, asset references and document snapshots."""
import sqlalchemy as sa
from alembic import op

revision = "0003_document_settings"
down_revision = "0002_named_accounts"
branch_labels = depends_on = None


def upgrade():
    op.add_column("company_settings", sa.Column("document_settings", sa.JSON(), nullable=True))
    op.add_column("company_settings", sa.Column("brand_assets", sa.JSON(), nullable=True))
    op.add_column("company_settings", sa.Column("custom_branding", sa.Boolean(), nullable=False, server_default=sa.false()))
    for table in ("quotations", "invoices"):
        op.add_column(table, sa.Column("document_snapshot", sa.JSON(), nullable=True))


def downgrade():
    raise RuntimeError("Restore a verified pre-upgrade backup to preserve document snapshots and branding.")
