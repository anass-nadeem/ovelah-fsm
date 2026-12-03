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
| Invitation and recovery rehearsal | A local STARTTLS relay accepted both messages. The delivered codes activated a sample staff member, reset their password and revoked the earlier session. The hosted Brevo verification also passed on 1 December 2026. |
| Local PostgreSQL recovery | Restarted a cold copy of an isolated cluster and matched every row fingerprint across all 23 tables. The restored ERP passed named login, tenant isolation, balances, PDF generation, continuing document numbers, and private photo access as the restricted production database role. |
| Local Docker staging | Both images built and the stack started on Debian under WSL. PostgreSQL initialization, the Alembic job and both app health checks passed. Docker reported just one published port, the TLS proxy on `127.0.0.1:18443`. |
| HTTPS and application smoke checks | The local certificate chain validated. Named sign-in issued a Secure, HttpOnly cookie, and the gateway rejected a write from a different origin. A sample UK invoice rendered to PDF using native Linux WeasyPrint and the restricted PostgreSQL application role. |
| Logical and encrypted backup recovery | Restored a PostgreSQL dump and verified the invoices. Ran the production backup script with a local Restic repository and sample private files, checked the repository, restored it, and compared exact file bytes and database row counts. |

The Docker rehearsal used the Phase 7 release candidate with synthetic data and a loopback Caddy certificate. The build caught a backend Dockerfile destination that needed a trailing slash for a multi-file copy. The corrected image built successfully. The hosted verification results are recorded below.

## Hosted staging verification on 1 December 2026

The Oracle staging deployment uses `staging.ovelah.com`, a public HTTPS certificate, PostgreSQL and a private Oracle Object Storage bucket in `uk-london-1`. The hosted records are synthetic demo and mail-verification fixtures. The release image is based on commit `ce63446`.

| Check | Result |
|---|---|
| HTTPS application | Public health check passed after the Brevo configuration was applied. Backend, frontend and PostgreSQL health checks passed. |
| Private Oracle storage | The application uploaded and downloaded a normalized demo photo. Anonymous download was denied. The backup independently read and verified the stored object. |
| Live application workflows | Named owner sign-in, customer, branch, job, quotation, invoice, photo and both document PDFs passed against the hosted demo. Desktop and mobile browser checks passed during the hosted rehearsal. |
| Hosted company isolation | Thirteen checks passed using the PILOT and MAILCHECK companies. Cross-company record, PDF and private-photo access was denied. User lists stayed company-scoped. Query-string ownership overrides were ineffective and body ownership overrides were rejected. |
| Brevo configuration | The existing verified domain and sender `anasnadeem@ovelah.com` are configured. Live invitation and recovery codes reached the approved Gmail inbox and were redeemed through the HTTPS gateway. Named staff login, company list isolation, revocation of the earlier session and login with the replacement password passed at 20:49 Pakistan time. The synthetic mail-test staff account was deactivated after verification. |
| Encrypted database and file backup | The existing `deploy/backup.sh` captured the PostgreSQL dump and private bucket files into a Restic 0.20.0 repository on the VM. The repository check passed. |
| Independent backup copy | A separate encrypted Restic repository on the operator's Windows PC received the snapshot over SSH. A complete data integrity check passed. Windows Task Scheduler completed the copy successfully. |
| Recovery from the PC copy | Snapshot `d82640d5`, copied from VM snapshot `69a76448`, was restored and verified. A fresh PostgreSQL instance matched all 23 table fingerprints, 34 rows and sequence values. The private object's SHA-256 matched the live bucket. |
| Restored application | An isolated production-mode backend using the restricted database role passed owner sign-in, ten collection reads, quotation and invoice PDFs, authenticated photo access, anonymous photo denial and continuing quotation numbering. The database and application checks took 10.5 seconds after backup extraction for this small fixture. |
| Isolation and cleanup | Recovery containers used an internal Docker network with zero published ports. Restored objects were mounted from a read-only private filesystem. The temporary containers, network and plaintext drill files were removed after verification. |

The VM backup runs daily at 02:00 UTC, which is 07:00 Pakistan time. The Windows task `Ovelah Staging Backup Copy` copies available snapshots at sign-in and hourly while the operator is signed in. PC copies require the PC to be awake, signed in and connected. The copy task checks that the newest snapshot is at most 26 hours old and records an acknowledgement timestamp on the VM after success. The current schedule can leave up to a day's database changes outside the latest scheduled snapshot. Additional delay applies while the PC is unavailable.

The private Windows backup folder is `%LOCALAPPDATA%\Ovelah\StagingBackup`. It contains the independent repository, encryption password file, copy script, last-run log, last-success timestamp and drill result. Access is limited to the operator, SYSTEM and administrators. VM configuration, backup credentials, logs and results are under `/home/ubuntu/.config/ovelah`, with the repository under `/home/ubuntu/.local/share/ovelah/staging-backups`. Backup commands copy the app bucket using its existing bucket-scoped credentials. Repository maintenance waits for concurrent PC copying to release its lock. SSH keepalives and a closed acknowledgement-command input prevent the PC task from waiting indefinitely on a disconnected session.

The operator approved 7 daily, 4 weekly and 3 monthly snapshots on both repositories. Retention groups snapshots by host and tags so the backup script's temporary paths share the same policy. Both retention runs and the post-retention repository checks passed. A complete read of the retained PC backup data passed after the final copy. Deployment environment settings, first-owner credentials and backup configuration are also captured in an encrypted `ovelah-staging-configuration` snapshot group for recovery onto a replacement VM. All six configuration files were restored from the PC repository and matched their source SHA-256 fingerprints. The temporary plaintext configuration copy was removed after verification.

The operator also approved backup-failure emails to `anas.contact.biz@gmail.com`. VM backup failures, PC copy failures, stale database snapshots and an off-server copy overdue by 36 hours are monitored. Each alert category is limited to one email per 24 hours. Labelled VM and PC alert-test emails were accepted by Brevo. Isolated checks covered failure exit codes, overdue detection, rate limiting and SMTP failure handling. The independent PC alert channel uses private SMTP configuration, so it can report a VM connection failure while the PC has internet access. Refresh both private alert configurations when rotating the SMTP key.

The completed recovery drill used the supported private filesystem storage path. Rehydrating Oracle storage uses `backend/migrate_files.py` with the restored object directory and a configured private target bucket. Final staff acceptance and the approved transfer of IES records remain open.

## Hosting budget check on 1 December 2026

Cached Oracle instance metadata identified the original VM at `132.145.16.245` as `VM.Standard.E5.Flex`, with 1 OCPU and 12 GB RAM in `uk-london-1`. E5 uses paid compute pricing. The account's billing mode, trial balance and expiry require confirmation in the Oracle Console. Oracle currently provides an A1 allowance equivalent to 2 OCPUs and 12 GB RAM in the home region. The operator reported one existing 50 GB boot volume. Adding the replacement's 50 GB boot volume brings combined storage to 100 GB, within the 200 GB home-region allowance. [Oracle Always Free resources](https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm)

Paid trial instances can be reclaimed after the trial period and applicable grace period. The encrypted PC backup provides an independent recovery source while the replacement is prepared. [Oracle Free Tier FAQ](https://www.oracle.com/cloud/free/faq/)

The replacement at `140.238.102.239` is running Ubuntu 24.04 ARM64 in `uk-london-1`. Actual metadata reports `VM.Standard.A1.Flex` with 1 OCPU and 6 GB RAM. Both application images built natively on ARM64. The backend Dockerfile now assigns copied application and migration files to its non-root runtime user. A check using privately permissioned source files passed. Deployment source files were made readable so PostgreSQL could read its bind-mounted initialization script. Runtime role initialization and restored-table grants were completed and verified. The runtime role has no superuser, role-creation, database-creation or schema-creation privileges.

The final source copy matched all 23 table fingerprints, 60 rows and sequence values after staging writes were paused. Twenty-two HTTPS checks passed against A1, covering named owner sessions, ten collection reads, company-scoped records and user lists, quotation and invoice PDFs, private Oracle photo access and anonymous denial. Five concurrent health requests completed in approximately 0.8 to 2 seconds over the operator's connection. Desktop sign-in and the loaded dashboard passed browser checks, including the fixture's GBP 195 outstanding amount. Customers, jobs, quotations and invoices displayed their expected fixture rows. The mobile dashboard loaded its figures without horizontal overflow. A further browser check through the public hostname passed sign-in, logout and denial of access after logout. Brevo STARTTLS authentication also passed from A1. Capacity for five mid-sized companies remains unverified.

The operator explicitly approved switching staging to A1, forwarding the original address during DNS propagation, stopping the original staging app and disabling its duplicate backup schedule. The original proxy forwarded to A1 over verified HTTPS during the switch. The original application containers were stopped and its backup cron entry was disabled. A1 has the approved daily backup schedule and retention. Its encrypted repository passed a complete data check, and the retargeted Windows copy task completed with result 0. The final post-switch PC repository passed a complete read of all seven snapshots and eight packs. The operator saved the direct Cloudflare A record, and both Cloudflare and Google DNS returned `140.238.102.239`. A normal public HTTPS request connected directly to A1 and passed health verification. The operator subsequently confirmed the original E5 instance shows `Stopped` in Oracle Console.

Stopping a Standard instance through Oracle Console or its API pauses compute billing. The original 50 GB boot volume is retained for recovery and counts toward the home-region storage allowance. The running A1 compute allocation and combined 100 GB boot storage fit the documented free allowances. The account's historical charges and trial-credit balance require the operator's billing-console review. [Oracle stopped-instance billing](https://docs.oracle.com/en-us/iaas/Content/Compute/Tasks/resource-billing-stopped-instances.htm)

After the E5 stop, its SSH endpoint became unavailable. Public A1 owner sign-in, quotation and invoice PDFs, private-photo access and logout passed again. Private deployment evidence is saved as `/home/ubuntu/.config/ovelah/a1-deployment-result.json`. The loaded dashboard screenshot is `.phase2/ovelah-staging-a1-dashboard.png` in the operator's workspace.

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
