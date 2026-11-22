# Phase 1 runtime preparation

Windows continues to use the existing SQLite location relative to the backend directory and the bundled or explicitly configured Windows PDF executable. PostgreSQL and containers are available for the production rehearsal. Changes are in the separate `phase-1-runtime` checkout.

## Environment

| Variable | Purpose |
|---|---|
| `OVELAH_ENV` | Defaults to `development`. The `production` mode validates required configuration at startup. |
| `DATABASE_URL` | Backend and Alembic connection URL. The local default is `sqlite:///./infinity_erp.db`. Existing Windows launchers can still set `INFINITY_DATABASE_URL`. PostgreSQL uses the psycopg driver. |
| `CORS_ORIGINS` | Comma-separated frontend origins. Development accepts the existing port 3000 loopback origins by default. Production requires explicit HTTPS origins. |
| `NEXT_PUBLIC_API_URL` | Browser API origin, compiled into the frontend at build time. Local default is `http://127.0.0.1:8000`. Rebuild when changing the public API origin. |
| `OVELAH_INTERNAL_API_URL` | Server-only API origin for the staff and PDF gateways. Compose sets it to the private backend service. |
| `OVELAH_APP_ORIGIN` | Expected origin for protected browser writes. Production requires the public HTTPS frontend origin. |
| `OVELAH_STORAGE_DIR` | Private local directory for photos and branding files. Mount this directory on a durable volume when rehearsing Compose. |
| `OVELAH_AUTH_CONFIG_PATH` | Optional path to the existing private shared-login file, used by the Windows transition. |
| `WEASYPRINT_EXE_PATH` | Optional location of the standalone Windows renderer. |

Use `backend/.env.example` and `frontend/.env.example` as Windows references. The Windows backend can receive process variables from PowerShell or Uvicorn's `--env-file` option. Run `create_database.py` with the same database environment before starting the API. The frontend reads `.env.local` or the build process environment. The repository's root `.env.example` is for Compose. `env/production.example` lists production values and intentionally leaves credentials blank. [Next.js environment variables](https://nextjs.org/docs/app/guides/environment-variables)

## Local container rehearsal

Use a new PostgreSQL password and a new database in a private Compose environment file. Set `DATABASE_URL` to a PostgreSQL URL with host `postgres` and the database name and user from that file. Encode special characters in the URL password. Keep the example files free of secrets.

Run `docker compose --env-file <private-file> config --quiet`, then `docker compose --env-file <private-file> up --build` for an isolated rehearsal. The frontend starts on loopback port 3041 and the API on 8041 by default. PostgreSQL is available on the internal container network. The startup sequence waits for PostgreSQL, runs the Alembic migrations, and then starts FastAPI and Next.js.

The Python container uses Debian Pango and Liberation fonts with WeasyPrint, and the Node and Python application services run as unprivileged users. The Compose database account is for the rehearsal. Phase 6 must set the production migration and runtime database roles, private network, HTTPS proxy and backups before a deployment. [WeasyPrint Linux dependencies](https://doc.courtbouillon.org/weasyprint/latest/first_steps.html)

## Database and rollback

The existing migration history still upgrades legacy IES SQLite files. On an empty PostgreSQL database the same revisions create identity sequences, composite tenant foreign keys, user and audit records, and document fields. Migration startup serializes concurrent PostgreSQL migration attempts. Business numbering remains tenant-specific using atomic database inserts and updates. [SQLAlchemy PostgreSQL driver and upserts](https://docs.sqlalchemy.org/en/20/dialects/postgresql.html)

This phase prepares an empty PostgreSQL schema. Rehearsed transfer of IES database rows and local files belongs to Phase 6. In particular, Phase 6 must reconcile the two historical dangling branch references before enforcing PostgreSQL foreign keys on transferred data. Preserve the original IES database and matching private storage during rollout. On development copies, revert to the matching Phase 5 frontend, backend and database snapshot if needed.

## Verification

| Check | Result |
|---|---|
| Backend integration tests | Eight passed using disposable SQLite databases and again using PostgreSQL 17.12. PostgreSQL ran the complete Alembic chain and exercised tenant scope, account permissions and concurrent quotation numbering. |
| IES SQLite migration | Both local IES sources passed integrity, historical value and repeated-upgrade checks on disposable copies. |
| Windows browser and PDF | The default Windows build passed desktop account, photo, branding and document workflows in Edge. The Windows renderer also generated historical IES quotation and invoice PDFs from a read-only source copy. |
| Native Linux PDF | Debian 12 under WSL generated a historical IES quotation and invoice from a disposable SQLite backup using Python 3.11 and WeasyPrint 70. Both documents rendered in memory. |
| Frontend startup and alternate API origin | Passed TypeScript and the production build. Invalid production origins stopped startup. The configured HTTPS origin received Secure, HttpOnly cookies. The combined mobile workflow passed at six viewport widths with a non-local public API origin. |
| Docker Compose configuration | The official Compose v5.6.0 CLI validated the rehearsal and production-reference environments. |

The later Phase 6 rehearsal built both release images, ran the full Compose stack and rendered a VAT invoice using native Linux WeasyPrint in the container. The loopback proxy, health checks and Alembic startup order passed. [Phase 6 rehearsal](PHASE-6.md)

## File inventory

16 files added, 55 modified and 1 replaced. The empty TypeScript Next.js configuration was replaced by the JavaScript startup configuration that the production image can load directly.

### Created

- `.env.example`
- `PHASE-1.md`
- `backend/.dockerignore`
- `backend/.env.example`
- `backend/Dockerfile`
- `backend/tests/check_pdf_runtime.py`
- `backend/tests/test_runtime_config.py`
- `env/production.example`
- `frontend/.dockerignore`
- `frontend/.env.example`
- `frontend/Dockerfile`
- `frontend/lib/api.ts`
- `frontend/lib/apiServer.ts`
- `frontend/lib/origins.mjs`
- `frontend/lib/runtimeConfig.mjs`
- `frontend/next.config.mjs`

### Modified

- `ROADMAP.md`
- `backend/app/accounts.py`
- `backend/app/auth.py`
- `backend/app/config.py`
- `backend/app/database.py`
- `backend/app/main.py`
- `backend/app/models/company_settings.py`
- `backend/app/routes/accounts.py`
- `backend/app/routes/job_files.py`
- `backend/app/routes/quotations.py`
- `backend/app/routes/settings.py`
- `backend/app/services/brand_assets.py`
- `backend/app/services/numbering_service.py`
- `backend/migrations/env.py`
- `backend/migrations/versions/0001_company_ownership.py`
- `backend/migrations/versions/0002_named_accounts.py`
- `backend/requirements.txt`
- `backend/tests/browser_staff.py`
- `backend/tests/compare_ies_pdfs.py`
- `backend/tests/rehearse_migration.py`
- `backend/tests/test_company_isolation.py`
- `docker-compose.yml`
- `frontend/app/api/preview/route.ts`
- `frontend/app/api/staff/[...segments]/route.ts`
- `frontend/app/assets/page.tsx`
- `frontend/app/balances/page.tsx`
- `frontend/app/branches/page.tsx`
- `frontend/app/clients/page.tsx`
- `frontend/app/credits/page.tsx`
- `frontend/app/expenses/page.tsx`
- `frontend/app/invoices/[id]/page.tsx`
- `frontend/app/invoices/page.tsx`
- `frontend/app/items/page.tsx`
- `frontend/app/jobs/[id]/page.tsx`
- `frontend/app/jobs/new/page.tsx`
- `frontend/app/jobs/page.tsx`
- `frontend/app/login/page.tsx`
- `frontend/app/page.tsx`
- `frontend/app/quotations/[id]/page.tsx`
- `frontend/app/quotations/page.tsx`
- `frontend/app/settings/page.tsx`
- `frontend/components/auth/AuthGate.tsx`
- `frontend/components/invoice/EditInvoiceForm.tsx`
- `frontend/components/invoice/InvoiceStatusActions.tsx`
- `frontend/components/invoice/[id]/page.tsx`
- `frontend/components/invoice/page.tsx`
- `frontend/components/layout/Sidebar.tsx`
- `frontend/components/quotation/EditQuotationForm.tsx`
- `frontend/components/quotation/QuotationForm.tsx`
- `frontend/components/quotation/QuotationHeader.tsx`
- `frontend/components/quotation/QuotationItemsTable.tsx`
- `frontend/components/quotation/QuotationStatusActions.tsx`
- `frontend/components/shared/DeleteButton.tsx`
- `frontend/tsconfig.json`
- `import/import_master_data.py`

### Replaced

- `frontend/next.config.ts`
