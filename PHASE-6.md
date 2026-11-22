# Launch rehearsal and IES cutover

The launch branch starts from the verified Phase 1 runtime. IES continues to use its current Windows installation. The first PostgreSQL transfer used a read-only connection to an IES SQLite source and performed upgrades and branch recovery on a disposable backup.

## Rehearsal results

| Check | Result |
|---|---|
| IES SQLite to PostgreSQL 17.12 | Verified 1,087 records from the active source and 567 from the older backup across 20 tables each. The active copy needed one recovered branch. The original quotation and invoice retain their branch ID. Foreign keys were enforced and verified. |
| Repeat import | The importer refused the populated target. The transfer always requires a new database initialized by the same Alembic revision. |
| Monetary values, dates, and numbering | The importer compared hashes of typed records in primary key order. This covered the decimal values, dates, timestamps, document numbers and company counters. PostgreSQL identities were advanced past the imported IDs. Naive legacy timestamps are stored using the existing UTC convention. |
| Existing files | The currently inspected Windows storage directory was empty, and the active IES database contained no uploaded documents. Default IES letterhead assets ship in the application image. Future file copies verify references, sizes and SHA-256 hashes. |
| Windows PDFs | Historical IES quotation and invoice smoke test passed against a fresh, read-only-source backup. |
| Frontend and browser | The standard production build, TypeScript and lint passed. Edge verified all three staff roles, authorized photos, branding and PDF workflows, plus mobile navigation and layout at six widths. The production gateway passed HTTPS origin, named login redirect, proxy address and Secure cookie checks on loopback. |
| Backend tests | All 12 passed on SQLite and again on PostgreSQL 17.12. |
| S3 rehearsal | The official SDK used an isolated S3 emulator for real application upload and download, a repeated checksummed transfer of both photos and branding, and cross-company access denial. The selected live bucket still needs a provider check. |
| Invitation and recovery rehearsal | A local STARTTLS relay accepted both messages. The delivered codes activated a sample staff member, reset their password and revoked the earlier session. Verification against the selected live mail account remains open. |
| Local PostgreSQL recovery | Restarted a cold copy of an isolated cluster and matched every row fingerprint across all 23 tables. The restored ERP passed named login, tenant isolation, balances, PDF generation, continuing document numbers, and private photo access as the restricted production database role. |
| Local Docker staging | Both images built and the stack started on Debian under WSL. PostgreSQL initialization, the Alembic job and both app health checks passed. Docker reported just one published port, the TLS proxy on `127.0.0.1:18443`. |
| HTTPS and application smoke checks | The local certificate chain validated. Named sign-in issued a Secure, HttpOnly cookie, and the gateway rejected a write from a different origin. A sample UK invoice rendered to PDF using native Linux WeasyPrint and the restricted PostgreSQL application role. |
| Logical and encrypted backup recovery | Restored a PostgreSQL dump and verified the invoices. Ran the production backup script with a local Restic repository and sample private files, checked the repository, restored it, and compared exact file bytes and database row counts. |

The Docker rehearsal used the Phase 7 release candidate with synthetic data and a loopback Caddy certificate. The build caught a backend Dockerfile destination that needed a trailing slash for a multi-file copy. The corrected image built successfully. Hosted staging still needs the selected domain's public certificate, live private storage, invitation and recovery delivery, and a restore from the chosen off-server backup repository. All IES data stayed local.

## Prepare a fresh rehearsal stack

Use a separate Compose project name, hostname, database volume, bucket and backup repository for the rehearsal. Keep the real SQLite app and database available throughout. Use synthetic data for an external staging environment until IES approves putting a specific data copy there.

1. Make a private copy of `env/production.example` outside the repository, with access limited to the deployment account. Set the distinct migration and runtime database credentials, HTTPS host, TLS contact address, private bucket and SMTP settings. Use `ovelah_app` in `DATABASE_URL` and the PostgreSQL initialization user in `OVELAH_MIGRATION_DATABASE_URL`. URL-encode passwords in both URLs.
2. Use the same Compose arguments for all steps, for example `docker compose -p ovelah-rehearsal --env-file /etc/ovelah/rehearsal.env -f docker-compose.yml -f compose.production.yml config --quiet`. Check that the public firewall exposes the HTTPS proxy and restricts administrator SSH. Route the approved hostname to the proxy before checking public certificate issuance.
3. Build the images, start only PostgreSQL, and run the Alembic service on the empty target. The database initialization script creates the application login and default privileges before migration. For an existing PostgreSQL volume, review its roles explicitly because PostgreSQL initialization scripts run only on first creation.
4. Run `python migrate_ies.py /source/ies.db` in the `migrate` service with the SQLite input mounted read-only. Use a SQLite online backup for final transfer after writes are paused. Run with no application traffic during import. Retain the source and the importer totals. Abort if the importer reports a schema mismatch, unknown relationship, precision change or populated target. Existing staff credentials, if present in the source, are carried forward. Session and reset tokens and the old shared credentials are discarded.
5. Run `python migrate_files.py /source/storage` in the `backend` service with the original private directory mounted read-only. Review the dry run, then repeat with `--apply` against the approved private bucket. The import copies database-referenced branding and job photos with their existing company namespaces. Existing objects must match. The old storage remains available for rollback. Keep the bucket private and use a bucket-scoped key with list, get and put access. Enable provider versioning and retain prior object versions through acceptance.
6. Bootstrap the first IES owner using `python bootstrap_owner.py --company IES` in an interactive backend task if the target has no owner. Enter the password directly at the prompt. Use only named accounts online. Start the stack, verify certificate validity, visit `/account`, and check `/healthz`. Configure external uptime checks for both routes.

The public browser uses the same-origin staff gateway. The build's `NEXT_PUBLIC_API_URL` is a distinct reserved HTTPS origin that lets the existing frontend dispatch API requests to that gateway. The backend itself is reachable only on the private Compose network.

## Backup and recovery drill

Schedule `deploy/backup.sh` after the first successful manual rehearsal. It requires Docker Compose, rclone, restic, the exact Compose project name, the private Compose environment path, a read-only rclone source, an independent backup repository and a private restic password file. It makes a PostgreSQL dump, checks the archive listing, copies immutable objects, and stores both in an encrypted backup snapshot. Provide enough local scratch space for one complete file copy. Retain the bucket and database backups in separate failure domains from the VPS.

Recover into an isolated project with an empty database and a separate private bucket. Check the restic repository and restore the selected snapshot to a private scratch folder. Restore the database using `pg_restore --single-transaction --no-owner --no-acl` as its migration login before starting Alembic or the application. Seed the runtime role using the normal PostgreSQL initialization script. Restore verified objects to the rehearsal bucket. Check the database row counts, owner login, file counts, checksums and historical PDF rendering after the restore. Record the time required and the latest recoverable backup timestamp before deciding on a backup schedule and retention policy.

## Go-live decision and rollback

IES should accept named sign-in, staff invitation and recovery email delivery, company isolation, customers, branches, jobs, quotations, invoices, PDFs, photo permissions, financial reports, mobile use, and a timed restore before public cutover. Use a copy for this review. Obtain explicit approval for the production host and upload of IES records before making the external data transfer. Use an approved maintenance window to pause IES writes, capture the final database and private files, repeat the rehearsed transfer, and confirm the last transaction and document counters.

Before opening online writes, rollback is reopening the unchanged localhost installation after checking the write freeze. Once online writes begin, stop online writes and reconcile new PostgreSQL records and files before resuming localhost. Simply reopening the older SQLite snapshot would omit those changes.

## Hosting estimate

The following public prices were checked on 22 November 2026. Treat advertised starting prices as estimates until the provider confirms the region, term, tax and checkout total.

| Required item | Advertised starting monthly price | Annual equivalent |
|---|---:|---:|
| OVHcloud VPS-1 with 4 GB RAM, 40 GB SSD and advertised traffic allowance | £3.31 excluding VAT | £39.72 |
| Hetzner private object storage with 1 TB storage and 1 TB egress included in its base price | €6.49 excluding VAT | €77.88 |
| Independent AWS Lightsail object storage with 100 GB storage and 250 GB transfer for encrypted off-server backups | US$3.00 | US$36.00 |
| **Starter annual total in the billed currencies** | **£3.31 + €6.49 + US$3.00** | **£39.72 + €77.88 + US$36.00** |

The estimate assumes the existing domain can supply an application subdomain and the encrypted backup set fits the 100 GB allowance. Add any renewal, additional traffic, storage or backup retention, paid email service and taxes using the approved region's prices. The VPS's included short backup is useful for operational recovery. Independent encrypted copies are still part of the estimate. [OVHcloud VPS](https://www.ovhcloud.com/en-gb/vps/) · [Hetzner Object Storage](https://www.hetzner.com/storage/object-storage/) · [AWS Lightsail](https://aws.amazon.com/lightsail/pricing/)

An AWS Lightsail Linux instance with a public IPv4 address and 4 GB of RAM is advertised at US$24 per month before storage and independent backups. Hetzner Cloud is also a candidate, but the retrieved page did not expose a comparable instance price for the chosen region. Confirm the checkout price and data-handling terms before selecting either. [AWS Lightsail](https://aws.amazon.com/lightsail/pricing/) · [Hetzner Cloud](https://www.hetzner.com/cloud/)

## Files

### Added

- `PHASE-6.md`, `compose.production.yml`, `deploy/Caddyfile`, `deploy/postgres-init.sh`, and `deploy/backup.sh`
- `backend/migrate_ies.py`, `backend/migrate_files.py`, and `backend/app/services/private_storage.py`
- `backend/tests/test_private_storage.py` and `backend/tests/test_transfer.py`
- `frontend/app/login/LegacyLogin.tsx`, `frontend/app/fonts/inter-latin.woff2`, `frontend/app/fonts/space-grotesk-latin.woff2`, and `frontend/app/fonts/OFL.txt`

### Modified

- `ROADMAP.md` and `env/production.example`
- `backend/Dockerfile`, `backend/requirements.txt`, `backend/app/auth.py`, `backend/app/database.py`, and `backend/app/main.py`
- `backend/app/routes/accounts.py`, `backend/app/routes/job_files.py`, and `backend/app/routes/settings.py`
- `backend/app/services/brand_assets.py`, `backend/app/services/pdf_service.py`, `backend/tests/test_document_settings.py`, and `backend/tests/test_runtime_config.py`
- `frontend/Dockerfile`, `frontend/app/layout.tsx`, `frontend/app/login/page.tsx`, `frontend/app/api/preview/route.ts`, and `frontend/app/api/staff/[...segments]/route.ts`

The transfer uses the existing Alembic schema.

### Deleted

None.
