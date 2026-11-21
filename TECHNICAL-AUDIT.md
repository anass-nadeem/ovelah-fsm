# Ovelah initial technical audit

19 November 2026. The baseline for development is commit af02c77 in the isolated Phase 2 repository. The IES working installation is a separate checkout of main at 8d3778b. The sample preview is a third runtime. Findings about the Phase 2 migration describe the development baseline.

## Architecture and operating workflows

Next.js App Router, TypeScript and Tailwind render the dashboard, master-data editors and job, quotation and invoice screens. Most pages fetch FastAPI directly and filter returned arrays in the browser. FastAPI uses Pydantic request/response schemas, SQLAlchemy sessions and a local SQLite file. Jinja templates feed WeasyPrint, with a Windows executable fallback. PDFs are generated on request. Local storage folders exist for attachments, FSRs, invoices and quotations. The four inspected folders contain zero files on this machine. This inventory cannot establish what another workstation or an external folder holds.

The working flow is customer → branch → job → quotation → approval → invoice and receiving PDF. Quotations retain revision descriptions. Invoices copy document lines and amounts. Expenses, assets, credits, balances, settings and the three IES import/repair utilities exist. The direct-invoice frontend submits to an absent backend endpoint. Documents and payments have models and empty route files. No general-purpose uploads, user administration, invitation or password recovery flow is wired in the baseline.

## Company boundary

The database session gets company identity from a verified login. CompanySession applies with_loader_criteria to ORM reads, updates and deletes and stamps inserted records. The migration covers 15 business tables including children, payments and documents. It also applies composite foreign keys, company-specific number uniqueness and one settings row per company. Job and quotation numbers use transactional company sequences. The invoice suffix comes from the approved quotation. Search/list screens read company-scoped APIs. Balance computation uses scoped ORM reads. PDF handlers load the document through the same session, and IES signature/stamp assets are limited to IES rendering.

The layer covers ORM operations. Direct engine connections, raw SQL, authentication lookups, maintenance scripts and future background jobs need explicit tenant handling. Composite constraints are in the migrated database and are not all represented in ORM metadata. Schema creation must run through Alembic. The old migration accepts recognised single-company legacy layouts; it is not a generic importer for pre-existing multi-company systems. PostgreSQL RLS requires transaction-local context, a restricted runtime database role and pool-reuse tests when PostgreSQL enters scope.

The Phase 2 integration scenario passed again before Phase 3 coding. It covers two synthetic companies, read/write separation, linked records, balances, PDF template selection, historical shared tokens, invoice suffix reuse across companies and concurrent numbering. Earlier rehearsals compared original business values on copies of both IES SQLite databases and generated historical PDFs. Two historical references to a missing branch were preserved. Uploaded-file isolation, account permissions and background work have no corresponding complete baseline workflow to certify.

## Security and operations

| Priority | Evidence and consequence | Next action |
|---|---|---|
| Release blocker | A shared password and signed company token identify a business but cannot attribute a change to a person. Logout clears browser storage. Independent session revocation and role boundaries are absent. | Add named identities, expiring server-side sessions and role checks. Keep the shared route during the approved transition. |
| Release blocker | The browser stores the 30-day legacy credential in localStorage. PDF previews place it in the URL, which may enter browser history and access logs. | Keep named-session tokens out of JavaScript storage and URLs. Provide authenticated PDF transport and test logout and deactivation. |
| High | The baseline has no enforced rate limit, technician assignment boundary or durable security audit history. | Add throttling, constrained job access and minimal audit records before introducing restricted users. |
| High | Database backups on the same machine and disposable rehearsals establish migration behaviour only. No independently restored off-server backup was evidenced. | Agree recovery targets, custody and retention. Restore database, file storage and credentials together in a rehearsal before cutover. |
| High | Tax, currency and branding are partly fixed. Non-IES PDFs can read current settings. Some forms contain IES customer-specific defaults. | Snapshot document terms and financial configuration in Phase 4. Compare actual IES PDFs before changing presentation. |
| Growth | Lists load full result sets, the dashboard aggregates in the browser, and the balance route combines invoices and credits in Python. PDF rendering occupies the request worker. | Measure per-company latency and query plans on synthetic volume. Add compatible paginated clients, SQL aggregates and measured indexes. Queue heavy tasks when measurements warrant it. |
| Deployment | SQLite-specific DDL, PRAGMAs and sequence upserts, fixed API origins and an empty Compose file are present. | Preserve Windows/local settings now. Test a separate PostgreSQL migration and Linux PDF image during Phase 1. |

SQLAlchemy Numeric and Python Decimal are present in backend monetary calculations. Browser totals still use JavaScript Number; later work must verify rounding using decimal arithmetic and preserve document snapshots. The app has no measured capacity for millions of rows. No production security, cost, availability, data residency or legal compliance claim can be substantiated from this repository.

## Ordered implementation and acceptance

1. Phase 3 adds tenant-bound accounts and a verified local owner bootstrap, server-side session revocation, role and assignment checks, owner-controlled user management, recovery, and auth audit events. Keep legacy credentials out of administration. Verify each role and data-preserving upgrades using separate databases. A real IES owner and acceptance of staff workflows precede any live authentication transition.
2. Phase 4 builds on owner permissions for branding and settings, tenant-private assets and immutable monetary/document snapshots. Reconcile with old invoice values and visual output. Approve changes to existing financial or numbering rules before cutover.
3. Phase 5 tests the same workflows at 360, 390, 430, tablet and desktop widths. Test touch, forms and document handling on physical phones.
4. Phase 1 follows acceptance of 3–5. Introduce environment-specific origins, PostgreSQL support and a portable Linux PDF runtime alongside Windows. Validate both configurations.
5. Phase 6 needs verified backups, recovery timings, document checksums, costed provider choices, region, access controls and monitoring. Rehearse on copies. Existing localhost remains available. Deployment and cutover require separate authorization.
6. Phase 7 adds per-company UK options and checks actual invoice/privacy and hosting requirements. Preserve Pakistani configuration. Review public claims only against confirmed deployments.

Authentication design references are the [OWASP password storage guide](https://cheatsheetseries.owasp.org/cheatsheets/Password_Storage_Cheat_Sheet.html) and [session management guide](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html).
