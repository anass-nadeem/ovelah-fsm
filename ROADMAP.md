# OVELAH — MASTER ENGINEERING ROADMAP

## Implementation status on 1 December 2026

| Phase | State |
|---|---|
| 0 | Existing local installation inspected. The initial eight-part review is in [TECHNICAL-AUDIT.md](TECHNICAL-AUDIT.md). |
| 2 | Implemented in the isolated Phase 2 checkout. The company isolation scenario and both read-only-source migration rehearsals passed. |
| 3 | IES confirmed named owner sign-in. Automated staff workflows and live Brevo invitation, activation, recovery and session-revocation checks passed. Final staff acceptance remains open. [Phase 3 verification, demo and recovery](PHASE-3.md) |
| 4 | Company settings, private branding assets, and document snapshots implemented on a separate branch. Migration, browser and historical PDF checks passed. [Phase 4 verification and demo](PHASE-4.md) |
| 5 | Responsive navigation, card lists and forms are implemented. Edge layout and touch checks passed at six viewport widths. Physical device verification is part of final acceptance. [Phase 5 verification](PHASE-5.md) |
| 1 | Windows, PostgreSQL and Linux PDF checks passed. The release candidate also passed a full local Docker build and startup rehearsal. [Phase 1 verification](PHASE-1.md) |
| 6 | Oracle staging HTTPS, hosted company isolation, private storage, live demo workflows, Brevo email delivery, approved backup retention, failure alerts and recovery from an independent Windows PC copy passed. The ARM64 A1 replacement passed native builds, database fingerprint comparison, 22 HTTPS checks and desktop/mobile browser checks. The operator approved the staging switch, direct DNS is verified, and the operator confirmed the original paid E5 VM is Stopped. Final staff acceptance and approval to transfer real IES records remain open. [Phase 6 rehearsal](PHASE-6.md) |
| 7 | UK document settings and mixed-rate VAT invoicing are implemented and tested. The live website review found hosting and provider descriptions that require reconciliation with the approved deployment. Privacy review and production hosting decisions remain open. [Phase 7 readiness](PHASE-7.md) |

Complete the roadmap phases before adding Google sign-in, expanded owner and employee dashboards, or additional privacy features. The roadmap includes role enforcement, data protection and the UK privacy readiness review.

IES will review the combined changes at the end. Automated phase checks continue during development, and any cutover to the operating installation still requires approval.

The following text preserves the requested roadmap and its acceptance criteria.

## Multi-Tenant SaaS Architecture, Security, Scalability, Mobile Experience and Production Deployment

Act as a senior software architect, senior full-stack engineer, database architect, SaaS security engineer and DevOps specialist.

You are responsible for taking my existing application, Ovelah, from a working local business-management system to a secure, scalable, production-ready, multi-tenant SaaS platform.

This is an existing application with real business users and business records. You must understand the existing codebase before making changes.

Your objective is not simply to make the application work online. Your objective is to establish a professional technical foundation capable of supporting hundreds or thousands of companies, multiple users per company, millions of business records and gigabytes or more of uploaded documents.

At the same time, keep infrastructure and operational costs as low as reasonably possible.

Do not compromise security, privacy, data integrity or recoverability to save money.

---

# PART 1 — UNDERSTAND THE PRODUCT

## 1. What is Ovelah?

Ovelah is a business-management platform for:

- HVAC contractors.
- MEP contractors.
- Facility-management companies.
- Electrical maintenance companies.
- Engineering service providers.
- Commercial maintenance businesses.

The application manages business operations, including:

- Companies and users.
- Customers and clients.
- Branches and locations.
- Jobs and service activities.
- Quotations.
- Invoices.
- Items and services.
- Expenses.
- Assets.
- Credits and balances.
- Company settings.
- Business documents and PDFs.
- Reports and operational records.

The long-term objective is to offer Ovelah as a subscription-based SaaS product.

Each subscribing company must have its own independent workspace, users, business records, branding, documents and configuration.

## 2. Existing technical stack

Inspect the actual repository and confirm its current implementation.

The known architecture includes:

**Frontend**
- Next.js.
- TypeScript.
- Tailwind CSS.

**Backend**
- Python.
- FastAPI.
- SQLAlchemy.

**Database**
- Existing SQLite installation.
- Alembic migrations where already configured.

**Other**
- Existing PDF generation functionality.
- Local storage for uploaded/generated files.
- Windows-based local development environment.

Known project structure:

- `backend/`
- `frontend/`

Do not assume that every detail above is still accurate. Verify the actual codebase.

## 3. Existing business installation

Infinity Engineering Solutions (IES) is the first real operating company using Ovelah.

The existing installation is used for real business operations.

Its existing:

- Customers.
- Branches.
- Jobs.
- Quotations.
- Invoices.
- Items.
- Expenses.
- Assets.
- Credits.
- Settings.
- Documents.
- Historical records.

must remain safe.

Infinity must not lose access to its current working system during development.

Preserving IES operations and data is more important than rushing implementation.

---

# PART 2 — COMPLETED WORK AND RESTRICTIONS

## Phase 0 — COMPLETED

Treat Phase 0 as complete.

Inspect existing work only when necessary to understand the application.

Do not unnecessarily recreate completed functionality.

## Phase 2 — MULTI-COMPANY SUPPORT — COMPLETED

The multi-company foundation has already been implemented.

Known completed work:

- Companies table.
- Company relationships across business data.
- company_id fields.
- Existing IES records assigned to IES.
- Company-level data filtering.
- Separate quotation and invoice numbering per company.

Do not recreate these features or introduce duplicate tables and migrations.

However, inspect and audit the implementation carefully.

Verify that:

- All company-owned records have appropriate company relationships.
- Every relevant query is company-scoped.
- Nested relationships cannot expose another company's data.
- Company-specific numbering is correctly implemented.
- Unique constraints are company-aware where necessary.
- Foreign key relationships cannot connect records belonging to different companies.
- Reports, PDFs, files and search results respect company boundaries.

Fix genuine gaps without destroying existing data.

## CRITICAL RESTRICTION — PHASE 1 MUST BE COMPLETED NEAR THE END

Do not implement Phase 1 during the initial development work.

I currently need the application to continue working on localhost for Infinity Engineering Solutions.

Until Phase 1 officially begins:

- Keep the localhost API URL working.
- Keep the current SQLite database working.
- Keep the existing Windows PDF generation setup.
- Do not introduce Docker as a requirement for local development.
- Do not replace existing CORS configuration.
- Do not force the application to use PostgreSQL.
- Do not remove Windows-specific dependencies.
- Do not require online hosting for normal development.
- Do not break existing local workflows.

You may prepare documentation and identify deployment requirements, but do not implement Phase 1 changes yet.

The final architecture must support both local development and production deployment.

---

# PART 3 — ARCHITECTURAL PRINCIPLES

These principles apply to the entire project.

## 1. Build a modular monolith first

Use a modular monolithic architecture.

Keep the backend logically separated into modules such as:

- Authentication.
- Users.
- Companies.
- Customers.
- Branches.
- Jobs.
- Quotations.
- Invoices.
- Items.
- Expenses.
- Assets.
- Credits.
- Documents.
- Settings.
- Reports.
- Notifications.
- Audit logs.

Each module should have clear responsibilities and controlled dependencies.

Avoid unnecessary microservices.

Do not introduce Kubernetes, complex service meshes, multiple databases or expensive distributed infrastructure without a demonstrated requirement.

The system should be designed so that components can be separated later without rewriting the entire application.

## 2. Design for growth, deploy for current demand

Build an architecture that can eventually support:

- Hundreds or thousands of companies.
- Multiple users per company.
- Millions of structured records.
- Large numbers of uploaded documents.
- Multiple simultaneous users.
- Increasing API traffic.
- Background processing.
- Large reporting workloads.

However, do not purchase infrastructure for hypothetical traffic.

Start with the least expensive reliable infrastructure that meets the real workload.

Scale when measurements justify it.

## 3. Avoid vendor lock-in

Prefer:

- Open-source technologies.
- PostgreSQL.
- Standard SQL.
- S3-compatible storage.
- Docker.
- Portable application configuration.
- Standard authentication and security practices.

The application should be movable between hosting providers without major code changes.

---

# PART 4 — PHASE 3: USER AUTHENTICATION AND ACCESS CONTROL

Implement a proper multi-company user authentication system.

## 1. Users

Create or complete the users model.

Each user should have:

- Unique user ID.
- Full name.
- Email.
- Secure password hash.
- Company ID.
- Role.
- Account status.
- Created timestamp.
- Updated timestamp.
- Last login where appropriate.

Requirements:

- Email uniqueness should be considered within the appropriate account model.
- Never store plaintext passwords.
- Never expose password hashes through API responses.
- Validate all user inputs.
- Prevent users from changing their company association through arbitrary requests.
- Support account activation and deactivation.

## 2. Authentication

Implement secure authentication using a well-established approach.

Evaluate the existing application architecture before choosing the final implementation.

Requirements:

- Secure password hashing using Argon2id or another established secure password-hashing algorithm.
- Login.
- Logout/session revocation.
- Protected API routes.
- Token expiration.
- Secure refresh-token rotation and revocation if refresh tokens are used.
- Password reset through a verified channel.
- Rate limiting on sensitive authentication endpoints.
- Appropriate protection against brute-force attacks.
- Secure cookie configuration where cookie-based authentication is used.
- CSRF protection where required.

JWT may be used if appropriate, but do not treat JWT itself as a complete authentication or authorization solution.

Avoid storing long-lived sensitive authentication tokens in insecure browser storage.

## 3. Roles and permissions

Implement these initial roles:

### Owner

- Full access to company operations.
- Manage company settings.
- Manage users.
- Assign roles.
- Manage customers and branches.
- Manage jobs.
- Manage quotations and invoices.
- Manage expenses, assets and credits.
- Access financial records and reports.

### Office Staff

- Access operational records.
- Create and update permitted customers and branches.
- Manage permitted jobs.
- Create and update quotations and invoices where authorized.
- Access permitted operational information.
- No access to owner-only administration unless explicitly granted.

### Technician

- View assigned jobs.
- View relevant customer and branch details.
- Update job progress.
- Add completion notes and relevant attachments.
- Submit job completion information.
- No default access to company-wide financial records or sensitive administrative settings.

Implement authorization on the backend.

Hiding buttons in the frontend is not sufficient.

Use a centralized permission system so permissions can be extended later.

## 4. User management

Create appropriate owner-controlled user-management functionality.

Owners should be able to:

- Invite users.
- Create user accounts.
- Assign roles.
- Deactivate users.
- Reactivate users.
- Reset or initiate password recovery.
- View relevant account activity.

Do not allow a user to create an account inside another company.

Do not invent IES staff names or email addresses.

## 5. GET /me

Implement an authenticated GET /me endpoint.

Return appropriate information:

- User ID.
- Name.
- Email.
- Role.
- Company ID.
- Company name.
- Relevant permissions.
- Account status.

The frontend must use this information to establish the current user's identity and company context.

Never trust a company ID supplied by the browser as proof of authorization.

## 6. IES migration

Create an owner account for IES.

Provide a secure method to create individual staff accounts.

Do not remove the existing shared-password authentication until:

- New authentication works.
- Existing IES users can log in.
- Permissions have been tested.
- Existing business workflows have been verified.

Perform a controlled transition.

---

# PART 5 — MULTI-TENANT SECURITY AND DATA ISOLATION

This is one of the most important parts of Ovelah.

A company must never access another company's confidential information.

## 1. Company isolation

Apply tenant isolation across:

- Customers.
- Branches.
- Jobs.
- Quotations.
- Invoices.
- Items.
- Expenses.
- Assets.
- Credits.
- Settings.
- Users.
- Documents.
- Reports.
- Search.
- Background tasks.
- Audit records.

All company-owned records must be scoped to the authenticated user's company.

## 2. Backend enforcement

Create a centralized tenant-context mechanism.

All protected services and database operations must obtain company context from the authenticated identity.

Do not rely on frontend filtering.

Do not rely on developers remembering to add company_id filters manually to every query.

Use reusable, centralized patterns for tenant-scoped access.

## 3. Database-level protection

Evaluate PostgreSQL Row-Level Security as an additional security layer.

If implemented:

- Set the company context securely for each database transaction/session.
- Ensure pooled connections cannot leak tenant context.
- Reset or overwrite context safely.
- Apply policies to all relevant tables.
- Test privileged and background-worker access separately.
- Ensure migrations and administrative tasks behave correctly.

Do not implement RLS superficially.

Also evaluate composite foreign keys or equivalent constraints to prevent cross-company relationships.

For example, a Company A invoice must never reference a Company B customer.

## 4. Cross-company security tests

Create automated tests attempting to:

- Read another company's customer.
- Update another company's invoice.
- Delete another company's job.
- Attach another company's branch to a record.
- Download another company's PDF.
- Access another company's uploaded file.
- Change company IDs in request payloads.
- Guess or reuse another company's record ID.
- Access another company's reports.
- Access another company's users.

All unauthorized attempts must be rejected.

Test both direct and nested relationships.

---

# PART 6 — DATABASE FOUNDATION AND SCALABILITY

PostgreSQL should be the production database.

SQLite may remain the local development database until Phase 1.

## 1. PostgreSQL

Use:

- PostgreSQL.
- SQLAlchemy.
- Alembic.

Design the database for long-term data growth.

Requirements:

- Correct foreign keys.
- Appropriate unique constraints.
- Check constraints where appropriate.
- Composite indexes where justified.
- Efficient joins.
- Safe transaction handling.
- Proper connection pooling.
- UTC timestamps.
- Timezone-aware presentation.
- Appropriate decimal types for financial amounts.
- Consistent data validation.

Never use floating-point values for financial calculations.

Use suitable decimal/numeric types.

## 2. Query performance

Optimize for large datasets.

- Avoid loading entire tables.
- Use pagination.
- Apply filtering at database level.
- Add indexes based on real query patterns.
- Avoid N+1 queries.
- Fetch only required fields.
- Use efficient joins.
- Review slow queries.
- Monitor database performance.
- Use appropriate connection pool settings.

Consider company_id indexes and commonly queried combinations such as:

- company_id + created_at.
- company_id + status.
- company_id + customer_id.
- company_id + invoice_number.

Do not blindly create every possible index.

Measure and justify index choices.

## 3. Financial data integrity

For invoices, quotations, expenses, credits and balances:

- Use proper database transactions.
- Preserve historical financial values.
- Avoid recalculating old documents using changed company settings.
- Store appropriate document-level tax and currency information.
- Prevent duplicate document numbers.
- Handle concurrent document creation safely.
- Use database constraints where possible.

Quotation and invoice numbering must remain independent for each company.

## 4. Growth strategy

Do not implement sharding or complex table partitioning prematurely.

Initially, use a well-designed PostgreSQL database.

Design so PostgreSQL can later be moved to a separate server.

Only consider partitioning, replicas, caching and advanced database architecture after observing actual workload and performance.

---

# PART 7 — PHASE 4: COMPANY-SPECIFIC BRANDING AND CONFIGURATION

Each company must be able to customize its business identity.

## 1. Company branding

Support:

- Company logo.
- Company name.
- Primary colour.
- Secondary colour.
- Address.
- Phone and email.
- Letterhead.
- Stamp.
- Authorized signature.
- Other relevant document assets.

Replace fixed company-specific assets with company-specific configuration.

The existing IES branding must remain intact.

## 2. Company settings

Extend the existing company_settings implementation.

Support:

- Currency.
- Tax configuration.
- Default tax rate.
- Tax-inclusive or tax-exclusive pricing.
- Document numbering.
- Quotation defaults.
- Invoice defaults.
- Payment terms.
- Relevant operational preferences.
- Date and regional formatting.

Do not hardcode one country's settings for all companies.

Each company's settings must be independent.

## 3. PDF templates

Make quotation and invoice PDFs company-specific.

Each document must use the relevant company's:

- Logo.
- Letterhead.
- Address.
- Branding colours.
- Stamp.
- Authorized signature.
- Currency.
- Tax configuration.
- Document numbering.
- Document-specific settings.

Preserve existing IES PDF appearance as closely as possible.

Do not change its layout without inspecting existing outputs.

Missing optional assets must not break PDF generation.

Test documents from multiple companies to ensure there is no branding or data leakage.

---

# PART 8 — FILE STORAGE AND DOCUMENT MANAGEMENT

Ovelah may eventually store gigabytes or more of documents.

Do not use PostgreSQL to store large binary files.

## 1. Storage architecture

Use PostgreSQL for:

- File metadata.
- Company ownership.
- File references.
- Document relationships.
- File type.
- Size.
- Upload timestamps.
- Relevant access information.

Use S3-compatible object storage for:

- PDFs.
- Images.
- Site photographs.
- Quotations.
- Invoices.
- Attachments.
- Other uploaded documents.

Create a storage abstraction so providers can be changed without rewriting business logic.

## 2. Security

- Each object must belong to a company.
- Use non-guessable object keys.
- Do not make confidential files publicly accessible by default.
- Use short-lived signed URLs when appropriate.
- Verify user permissions before every download or preview.
- Verify company ownership before upload, update or deletion.
- Validate MIME types and actual file content where appropriate.
- Enforce file-size limits.
- Prevent path traversal.
- Prevent unsafe file uploads.
- Do not trust filenames supplied by users.

## 3. Storage cost

Choose an inexpensive, reliable S3-compatible provider.

Compare:

- Storage cost.
- Download/egress cost.
- API request charges.
- Backup and versioning options.
- Geographic availability.
- Data residency.
- Security controls.

Do not choose a provider based only on its advertised storage price.

Explain the real cost trade-offs.

## 4. Existing files

Preserve all existing IES files.

Design a migration process that copies files safely and verifies their integrity.

Do not delete old files until the new copies are verified and the migration is accepted.

---

# PART 9 — SECURITY AND PRIVACY

Security is a core product requirement, not an optional future enhancement.

## 1. Application security

Implement:

- HTTPS in production.
- Secure authentication.
- Backend authorization.
- Tenant isolation.
- Secure password hashing.
- Rate limiting.
- Input validation.
- Output handling appropriate to the context.
- Secure file uploads.
- Secure session handling.
- CSRF protection where needed.
- Protection against SQL injection through safe database practices.
- Appropriate XSS protections.
- Secure CORS configuration.
- Secure secret handling.
- Dependency vulnerability checks.

## 2. Infrastructure security

- Restrict server ports.
- Configure firewall rules.
- Use SSH key authentication.
- Disable unnecessary services.
- Keep operating-system packages updated.
- Keep application dependencies updated.
- Run services with least privilege.
- Avoid running the application as root.
- Restrict database network access.
- Keep secrets outside source control.
- Configure appropriate logging and monitoring.

## 3. Encryption

Use HTTPS for data in transit.

Protect database and backup storage at rest through suitable infrastructure encryption.

Assess whether particular sensitive fields require additional application-level encryption.

Do not invent encryption guarantees or claim end-to-end encryption unless genuinely implemented.

## 4. Audit logging

Introduce audit logging for important events, such as:

- Login attempts.
- Failed authentication.
- User creation.
- Role changes.
- Account deactivation.
- Financial document creation and modification.
- Important record deletions.
- Company setting changes.
- Sensitive document access where justified.

Audit logs should include relevant actor, company, action, timestamp and record reference.

Do not store passwords, tokens or unnecessary confidential content in logs.

## 5. Privacy

Design for company data ownership.

Support future capabilities for:

- Company data export.
- Account deletion.
- Data retention.
- Data archival.
- User access management.
- Data processing transparency.

Do not claim GDPR compliance or other legal compliance merely because privacy features exist.

Identify legal and operational requirements that need professional review.

---

# PART 10 — BACKUPS AND DISASTER RECOVERY

A backup must be independent of the server it protects.

Implement:

- Automated database backups.
- Encrypted backups.
- Off-server storage.
- Backup retention.
- Backup monitoring.
- Failure alerts.
- Documented restoration steps.
- Regular restoration tests.
- File-storage recovery strategy.

Do not keep the only backup on the same VPS as PostgreSQL.

Do not assume provider-level VPS snapshots replace database backups.

Define realistic:

- Recovery Point Objective (RPO).
- Recovery Time Objective (RTO).

Do not promise zero data loss or instant recovery unless the architecture supports it.

Before any important migration:

1. Create a database backup.
2. Verify the backup exists.
3. Restore it to a test environment.
4. Run the migration against the restored copy.
5. Verify record counts and relationships.
6. Test application workflows.
7. Only then consider production migration.

---

# PART 11 — PHASE 5: MOBILE RESPONSIVENESS

Make the existing application fully responsive.

Do not create separate Android or iOS applications at this stage.

Use the same web application for desktop, tablet and mobile.

## 1. Navigation

- Collapsible sidebar.
- Mobile menu button.
- Responsive navigation.
- Appropriate touch targets.
- No horizontal overflow.

## 2. Tables

Convert large tables into responsive cards on small screens where appropriate.

Prioritize:

- Customers.
- Branches.
- Jobs.
- Quotations.
- Invoices.
- Expenses.
- Assets.

Do not merely shrink desktop tables.

## 3. Forms

Make all important forms usable on mobile.

Pay attention to:

- Customer creation.
- Branch creation.
- Job creation and updates.
- Quotation creation.
- Invoice creation.
- Expense entry.
- Document uploads.
- Search and filters.

## 4. Testing

Test approximately:

- 360px width.
- 390px width.
- 430px width.
- Tablet widths.
- Desktop widths.

Test important workflows.

If physical phone testing is unavailable, document the remaining manual tests.

Preserve the existing desktop experience.

---

# PART 12 — BACKGROUND TASKS AND PERFORMANCE

Heavy work should not unnecessarily block API requests.

Potential future background tasks include:

- Large PDF generation.
- Bulk document exports.
- Bulk imports.
- Email notifications.
- Reports.
- Document processing.
- Data migration.

Evaluate a lightweight background task architecture.

Do not introduce Redis, Celery or additional services unless actual workload justifies them.

Keep the system simple and inexpensive initially.

The design should allow background workers to run separately later.

---

# PART 13 — MONITORING AND OBSERVABILITY

Implement practical operational visibility.

Monitor:

- Application errors.
- API response times.
- Slow database queries.
- CPU usage.
- Memory usage.
- Disk usage.
- PostgreSQL database size.
- Object-storage usage.
- Failed background tasks.
- Authentication failures.
- Backup success and failure.

Use low-cost monitoring options.

Avoid collecting sensitive user information unnecessarily.

Never log:

- Passwords.
- Access tokens.
- Refresh tokens.
- Payment credentials.
- Unnecessary customer-sensitive information.

Provide useful diagnostic logs without exposing confidential data.

---

# PART 14 — PHASE 1: DEPLOYMENT PREPARATION

IMPORTANT: Complete this phase only after Phases 3, 4 and 5 are completed and tested.

This phase must not break local Windows development.

## 1. Frontend API configuration

Replace hardcoded:

http://127.0.0.1:8000

references with:

NEXT_PUBLIC_API_URL

Approximately 31 references were previously identified, but search the entire repository.

Requirements:

- Centralize API configuration.
- Support environment-specific values.
- Keep localhost as the development default.
- Avoid duplicating API URLs.
- Verify all API calls use the centralized configuration.

## 2. Backend CORS

Replace hardcoded localhost-only configuration with:

CORS_ORIGINS

Support multiple origins.

Keep localhost origins for development.

Production must only allow the intended frontend origins.

Do not configure unrestricted CORS with credentials.

## 3. Database configuration

Move the database URL into environment configuration.

Support:

- SQLite for local development.
- PostgreSQL for production.

Never commit database credentials.

Do not make PostgreSQL mandatory for normal local development.

## 4. PDF generation

Replace Windows-specific production dependencies with a Linux-compatible PDF generation setup.

Requirements:

- Linux-compatible WeasyPrint installation.
- Docker-based production environment.
- Required system libraries installed correctly.
- Existing Windows development workflow preserved.
- Existing IES PDF layouts preserved.

Test generated quotations and invoices in both environments.

## 5. Environment management

Create appropriate:

- Development environment configuration.
- Production environment configuration.
- Example environment file without secrets.

Validate required environment variables at startup.

Do not expose secrets to frontend code.

---

# PART 15 — PHASE 6: PRODUCTION DEPLOYMENT

Only begin after Phase 1 has been completed and tested.

## 1. Database migration

Move production to PostgreSQL.

Requirements:

- Alembic migrations.
- Existing IES records preserved.
- Foreign keys verified.
- Company relationships verified.
- Financial data verified.
- Document numbering verified.
- Date and timezone handling verified.
- Monetary precision verified.

Run the migration on a copy of the actual IES database first.

Never delete or overwrite the original database during migration testing.

## 2. File migration

Move existing uploaded and generated files to object storage.

Verify:

- File counts.
- File sizes.
- File integrity using checksums where practical.
- Company ownership.
- Document relationships.
- Download permissions.

Keep the old storage intact until migration acceptance.

## 3. Cost-efficient hosting

Evaluate a low-cost VPS provider such as Hetzner and compare other reliable alternatives.

Do not automatically choose the most expensive option.

Initial architecture may use one VPS for:

- Next.js.
- FastAPI.
- PostgreSQL.
- Reverse proxy.
- Lightweight background tasks.

Use external object storage and independent off-server backups.

Estimate:

- Monthly hosting cost.
- Storage cost.
- Backup cost.
- Bandwidth cost.
- Domain cost if applicable.
- Total annual cost.

Clearly separate mandatory costs from optional costs.

## 4. Deployment

Use Docker for production portability.

Configure:

- Reverse proxy.
- HTTPS.
- PostgreSQL.
- Application services.
- Persistent volumes where necessary.
- Environment secrets.
- Backups.
- Monitoring.
- Restart policies.
- Health checks.

Keep the database inaccessible from the public internet.

Do not store the only copy of business data inside a disposable container.

## 5. Cutover

First deploy using a copy of IES data.

Test:

- Login.
- Roles.
- Company isolation.
- Customers.
- Branches.
- Jobs.
- Quotations.
- Invoices.
- PDF generation.
- File uploads and downloads.
- Financial calculations.
- Reports.
- Mobile experience.
- Backups and restoration.

Keep the original localhost installation operational.

Do not cut over Infinity to the online version until I explicitly approve it.

---

# PART 16 — PHASE 7: UK MARKET READINESS

Prepare Ovelah for UK-based HVAC, MEP, facilities-management and maintenance businesses.

Do not break Pakistani company configurations.

## 1. Localization

Support company-specific:

- GBP.
- UK date format (DD/MM/YYYY).
- Timezone.
- Tax configuration.
- VAT.
- Document formatting.
- Regional settings.

Do not globally force GBP or UK settings.

## 2. VAT

Support configurable VAT, including the UK standard rate of 20%.

Support:

- Tax-inclusive pricing.
- Tax-exclusive pricing.
- VAT rates.
- Net amount.
- VAT amount.
- Gross total.
- VAT registration details where applicable.
- Tax point where relevant.
- Company-specific tax configuration.

Do not assume every UK company is VAT-registered.

Do not hardcode 20% as a universal tax rate.

Review the relevant UK invoice requirements before finalizing document templates.

## 3. UK invoice readiness

Review and support relevant fields, including:

- Supplier information.
- Customer information.
- Invoice number.
- Invoice date.
- Tax point where required.
- Description of services.
- Net amount.
- VAT rate.
- VAT amount.
- Gross total.
- VAT registration number where applicable.

Preserve the existing Pakistani invoice configuration.

## 4. UK GDPR and privacy readiness

Review:

- Personal data handling.
- Access control.
- Data retention.
- Data export.
- Deletion procedures.
- Security controls.
- Data backup.
- Data hosting region.
- International data transfers.
- Subprocessors.
- Privacy policy.

Identify anything that requires legal advice.

Do not claim GDPR compliance without verifying the technical and organizational requirements.

## 5. Website

Review ovelah.com.

The website previously mentioned hosting in Japan.

Do not update the hosting location claim until the actual production region is confirmed.

Do not claim:

- UK hosting.
- GDPR certification.
- Security certifications.
- Backup guarantees.
- Encryption standards.

unless they are genuinely implemented and verified.

---

# PART 17 — PERFORMANCE AND SCALING ROADMAP

Use staged scaling.

## Stage 1: Initial deployment

Keep costs low.

- One affordable VPS.
- Next.js.
- FastAPI.
- PostgreSQL.
- Reverse proxy.
- External object storage.
- Independent database backups.
- Basic monitoring.

## Stage 2: Growing customer base

When measurements justify it:

- Move PostgreSQL to a separate server or managed service.
- Separate background workers.
- Add caching for demonstrated bottlenecks.
- Optimize queries and indexes.
- Increase server capacity.
- Improve monitoring.
- Introduce more sophisticated backup and recovery.

## Stage 3: Larger SaaS operation

When actual demand requires it:

- Multiple application instances.
- Load balancing.
- Dedicated background workers.
- Database replicas.
- More advanced tenant isolation.
- Table partitioning where appropriate.
- Additional monitoring and security infrastructure.

Do not implement Stage 2 or Stage 3 infrastructure prematurely.

Design the application so these upgrades do not require a major rewrite.

---

# PART 18 — COST OPTIMIZATION POLICY

Cost efficiency is a mandatory engineering requirement.

Before introducing any paid product, service or additional server:

1. Explain why it is needed.
2. Check whether existing infrastructure can handle the requirement.
3. Compare free and low-cost alternatives.
4. Estimate monthly cost.
5. Estimate annual cost.
6. Explain reliability and security trade-offs.
7. Recommend the cheapest option that satisfies the requirement safely.

Prefer:

- Open-source software.
- Self-hosting where practical.
- S3-compatible object storage.
- Portable infrastructure.
- Efficient database design.
- Resource-efficient services.

Do not pay for infrastructure simply because a SaaS company recommends it.

Do not compromise:

- Data isolation.
- Authentication.
- Backups.
- Encryption where needed.
- Recovery.
- Financial integrity.

Saving a few dollars is not worth losing customer data.

---

# PART 19 — TESTING AND QUALITY REQUIREMENTS

Every phase must be tested before it is considered complete.

## Backend

- Unit tests.
- API integration tests.
- Authentication tests.
- Permission tests.
- Tenant-isolation tests.
- Database tests.
- Migration tests.
- Financial calculation tests.
- File authorization tests.

## Frontend

- TypeScript checks.
- Linting.
- Production build.
- Authentication flow tests.
- Role-based navigation tests.
- Form validation tests.
- Mobile responsiveness tests.
- API error handling.

## Security

Test:

- Cross-company access.
- Unauthorized API access.
- Invalid tokens.
- Expired tokens.
- Role escalation attempts.
- Insecure file access.
- Malicious file uploads.
- Sensitive information in logs.
- Rate limiting.

Do not mark tests as passed unless they were actually executed.

If tests cannot run because of missing dependencies or unavailable infrastructure, state that clearly.

---

# PART 20 — DEVELOPMENT WORKFLOW

Do not rewrite the application in one massive operation.

Follow this exact order:

1. Inspect and audit completed Phase 0.
2. Inspect and security-audit completed Phase 2.
3. Complete Phase 3 — Authentication and authorization.
4. Complete Phase 4 — Company branding and configuration.
5. Complete Phase 5 — Mobile responsiveness.
6. Complete Phase 1 — Deployment preparation.
7. Complete Phase 6 — Production deployment.
8. Complete Phase 7 — UK market readiness.

## Before implementation

Inspect:

- Full repository structure.
- Existing backend models.
- Existing schemas.
- Existing API endpoints.
- Existing database migrations.
- Existing company isolation.
- Existing authentication.
- Existing frontend routing.
- Existing components.
- Existing API configuration.
- Existing PDF generation.
- Existing storage.
- Existing tests.

Then produce a report containing:

1. Current architecture.
2. Completed functionality.
3. Incomplete functionality.
4. Security weaknesses.
5. Database risks.
6. Scalability limitations.
7. Dependencies between phases.
8. Implementation plan.

Do not begin modifying Phase 1.

After the report, begin Phase 3.

## During each phase

- Explain the planned changes.
- Implement the actual code.
- Keep existing functionality working.
- List files created.
- List files modified.
- List files deleted, if any, and explain why.
- Explain database migrations.
- Run tests.
- Report actual test results.
- Explain manual verification requirements.
- Update ROADMAP.md.

Never mark a task complete just because code has been written.

A task is complete only after implementation and appropriate verification.

Do not proceed past a phase with unresolved critical failures.

## Database and file safety

Before destructive or high-risk operations:

- Create a backup.
- Verify the backup.
- Use a copy for testing.
- Preserve the original.
- Document rollback steps.

Never reset the database.

Never delete existing IES documents.

Never silently overwrite financial records.

## Decision-making

Use engineering judgment for normal implementation details.

Ask me before making irreversible decisions affecting:

- Existing business workflows.
- Financial calculations.
- Document numbering.
- Data migrations.
- Authentication transitions.
- Company permissions.
- Production cutover.
- Deletion or replacement of existing data.

Do not ask unnecessary questions when the answer can be established by inspecting the codebase.

---

# FINAL SUCCESS CRITERIA

Ovelah must eventually be:

1. A secure multi-tenant SaaS platform.
2. Capable of supporting many independent companies.
3. Designed for substantial relational data and document growth.
4. Protected against cross-company data leakage.
5. Equipped with proper authentication and role-based permissions.
6. Able to maintain company-specific branding and document templates.
7. Responsive on desktop and mobile.
8. Based on PostgreSQL in production.
9. Equipped with scalable, secure file storage.
10. Equipped with independent backups and tested recovery procedures.
11. Portable across hosting providers.
12. Cost-efficient at initial deployment.
13. Ready to scale when real customer usage increases.
14. Compatible with Pakistani and UK business configurations.
15. Capable of preserving existing Infinity Engineering Solutions data and workflows.

**NON-NEGOTIABLE PRIORITIES**

- Data safety above speed.
- Security above convenience.
- Privacy above unnecessary data collection.
- Company isolation above frontend appearance.
- Financial accuracy above shortcuts.
- Low cost without sacrificing reliability.
- Preserve Infinity's existing localhost installation until I approve the migration.

Start by inspecting the repository and producing the initial technical audit.

Do not modify Phase 1 at the beginning.

Do not deploy anything.

Do not delete, reset or overwrite existing data.

After the audit, start Phase 3 and work systematically through the roadmap.
