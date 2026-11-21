"""Add named identities without modifying any historical business row."""
from alembic import op

revision = "0002_named_accounts"
down_revision = "0001_company_ownership"
branch_labels = depends_on = None


def upgrade():
    op.execute("""CREATE TABLE users (
        id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES companies(id),
        full_name TEXT NOT NULL, email TEXT NOT NULL, password_hash TEXT,
        role TEXT NOT NULL CHECK(role IN ('owner','office','technician')),
        active BOOLEAN NOT NULL, created_at INTEGER NOT NULL, updated_at INTEGER NOT NULL,
        last_login INTEGER, UNIQUE(company_id,email), UNIQUE(company_id,id))""")
    op.execute("""CREATE TABLE account_tokens (
        digest TEXT PRIMARY KEY, company_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
        purpose TEXT NOT NULL CHECK(purpose IN ('session','invite','reset')), expires INTEGER NOT NULL,
        FOREIGN KEY(company_id,user_id) REFERENCES users(company_id,id))""")
    op.execute("CREATE INDEX ix_token_user ON account_tokens(company_id,user_id)")
    op.execute("CREATE INDEX ix_token_expiry ON account_tokens(expires)")
    op.execute("""CREATE TABLE job_assignments (
        job_id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL, user_id INTEGER NOT NULL,
        completion_notes TEXT, FOREIGN KEY(company_id,job_id) REFERENCES jobs(company_id,id) ON DELETE CASCADE,
        FOREIGN KEY(company_id,user_id) REFERENCES users(company_id,id))""")
    op.execute("CREATE INDEX ix_assigned_jobs ON job_assignments(company_id,user_id)")
    op.execute("""CREATE TABLE auth_limits (
        scope TEXT PRIMARY KEY, starts INTEGER NOT NULL, attempts INTEGER NOT NULL)""")
    op.execute("""CREATE TABLE account_events (
        id INTEGER PRIMARY KEY, company_id INTEGER NOT NULL REFERENCES companies(id),
        actor_id INTEGER, action TEXT NOT NULL, target_id INTEGER, occurred INTEGER NOT NULL,
        FOREIGN KEY(company_id,actor_id) REFERENCES users(company_id,id))""")
    op.execute("CREATE INDEX ix_account_events ON account_events(company_id,occurred)")


def downgrade():
    raise RuntimeError("Restore a verified pre-upgrade backup to revert identity data.")
