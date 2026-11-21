# Phase 3 staff accounts

This checkout runs separately from the IES operating installation. Development started at Phase 2 commit `af02c77`. Alembic revision `0002_named_accounts` adds users, hashed one-time codes and session records, technician assignments, authentication rate limits and account activity. Registration is controlled by an owner. Owners can invite staff, set roles, suspend or reactivate access and initiate password recovery.

## Try it on the existing Windows workstation

1. Double-click `Test-Staff.cmd` in this checkout. Keep the command window open. The launcher opens an isolated Edge window on a free loopback port with a fresh sample database. It prints a new demo password each time.
2. Use company code `IES`. Sign in as `owner@example.com` and open **Staff accounts**. Try creating a sample customer, branch and job. Assign the job to **Sample Technician**.
3. Log out and sign in as `tech@example.com` with the same demo password. Open the assigned job, enter progress and completion notes, and upload a small JPEG or PNG. Sign in as `office@example.com` to check operational access.
4. Press Enter in the command window to finish. The demo discards its SQLite database and photos. It uses synthetic identities and blocks delivery of real email. Use the Edge window opened by the launcher throughout.

The launcher uses the local Phase 2 Python environment, the production build in this checkout, and Playwright from the local QA folder. For other workstations, install the backend requirements and Playwright in a development virtual environment, install Microsoft Edge, and run `npm ci` and `npm run build` in `frontend`. From `backend`, run `python tests/browser_staff.py --interactive`.

## Authorization and transition

| Role | Business access |
|---|---|
| Owner | Company operations, financial records, settings, staff, assignments and account activity. |
| Office staff | Operational customers, branches, jobs, items, quotations, invoices and technician assignments. Can read settings. General deletion and staff administration require an owner. |
| Technician | Assigned jobs, linked customers and branches, progress, completion notes and job photos. |
| Existing shared login | Existing company business access. Staff administration requires a named owner. |

Named passwords use salted PBKDF2-HMAC-SHA256. The browser receives an HTTP-only, same-site cookie. Sessions expire in eight hours, and named logout revokes the session server-side. Deactivation, access changes and password reset revoke outstanding credentials. Tenant identity comes from the authenticated session. The transition still permits the existing shared login and historical tokens, which carry broad company access. Restricting a named account only becomes effective for a person once they cease using the shared credential.

## Invitation and recovery delivery

The operator selected a Gmail sender. Set `OVELAH_SMTP_HOST` to `smtp.gmail.com`, `OVELAH_SMTP_PORT` to `587`, and `OVELAH_MAIL_FROM` and `OVELAH_SMTP_USER` to the mailbox address in the private backend process environment. For an eligible Gmail account using an app password, supply it through `OVELAH_SMTP_PASSWORD`. Keep it in local secret storage. TLS certificate checks are enabled. Verify mailbox eligibility and control, and authorize delivery to a designated tester before the real delivery rehearsal. [Google app-password requirements](https://support.google.com/accounts/answer/185833)

The email contains a single-use code valid for 30 minutes. Staff enter it on **Use invitation or recovery code**. During acceptance, confirm the intended mailbox receives the email, set a password, confirm login, request recovery, and confirm the previous session expires. API integration tests substitute a test mail transport.

## First real owner and acceptance

An IES acceptance database has been restored on the operator workstation. The confirmed temporary owner is provisioned there and can set a password from the local acceptance launcher. A disposable duplicate passed owner sign-in, role and business-record reads, historical quotation and invoice PDF rendering, and logout. The Windows PDF renderer handled the fallback when the Python library could not load its native dependencies.

Obtain the authorized IES owner's full name and verified login email. The sender address is a separate decision. On an explicitly selected, restored acceptance database, run `python bootstrap_owner.py --company IES` from the isolated backend environment after applying its migrations. Set `INFINITY_DATABASE_URL` to the restored SQLite file's absolute URL first. The owner enters their password at the hidden prompt. The command only creates the first owner of an existing company.

IES acceptance includes the owner and staff signing in, reviewing actual role assignments, and performing a representative customer → branch → job → quotation → invoice → PDF workflow on the restored copy. Compare the records, totals, numbering and documents to existing IES examples. Record acceptance before scheduling any change to the shared login. The two historical links to a missing branch require a separate business reconciliation.

## Rehearsal and rollback

The migration rehearsal opens a source SQLite database read-only, creates a disposable SQLite online backup, fingerprints its original business columns and rows, and checks the values and IES ownership after running the full upgrade twice. Both local IES database files passed this check.

Before a future authorized cutover, pause writes, capture the code revision, an SQLite online backup, local storage and the private authentication configuration together. Verify SQLite integrity, compare row counts and document checksums, and rehearse restoring the matched set in a separate directory. Verify login, role permissions, historical records, financial totals and PDFs there. Keep an independent copy and record custody and recovery time. The existing local backup and migration rehearsals alone do not establish off-site disaster recovery.

The Phase 3 downgrade deliberately refuses to drop identity and audit data. To reverse a trial, stop the trial servers and return to the previous checkout and its matched database and storage. If any real writes occurred after a future cutover, preserve them, reconcile the differences and obtain approval before switching back. Replacing the operating database with an older copy would lose intervening work.

## Repeat the checks

| Check | Result |
|---|---|
| Four backend integration tests | Passed. Covered tenant-scoped records and numbering, permission boundaries, staff lifecycle, mocked email delivery, rate limits, and file authorization. |
| Migration rehearsal | Both IES sources passed on read-only copies. Business values and ownership matched after two upgrades. SQLite integrity checks passed. |
| Frontend lint, TypeScript and production build | Passed. |
| Edge browser workflow | Passed for owner, office staff and technician. Verified failed and successful sign-in, role navigation, session revocation, same-origin checks, job assignment, saved completion notes, job photo upload and download, and Windows invoice PDF generation on sample records. |

Gmail delivery and staff acceptance on the restored IES copy remain open. The named owner's personal password setup and first sign-in are part of that acceptance.

From the isolated backend directory, run `python -m unittest discover -s tests` and `python tests/rehearse_migration.py "<source-db-path>"`. The API scenarios use temporary databases and test accounts. From the isolated frontend directory, run `npm run lint` and `npm run build`, followed by `python tests/browser_staff.py` in the backend with Playwright and Edge available.

## File inventory

The branch adds 20 files and modifies 46.

### Created

- `PHASE-3.md`
- `ROADMAP.md`
- `TECHNICAL-AUDIT.md`
- `Test-Staff.cmd`
- `backend/app/accounts.py`
- `backend/app/permissions.py`
- `backend/app/routes/accounts.py`
- `backend/app/routes/job_files.py`
- `backend/app/schemas/tenant.py`
- `backend/bootstrap_owner.py`
- `backend/migrations/versions/0002_named_accounts.py`
- `backend/tests/browser_staff.py`
- `backend/tests/test_staff_accounts.py`
- `frontend/app/account/page.tsx`
- `frontend/app/api/preview/route.ts`
- `frontend/app/api/staff/[...segments]/route.ts`
- `frontend/app/users/page.tsx`
- `frontend/components/JobWork.tsx`
- `frontend/eslint.config.mjs`
- `frontend/lib/identity.tsx`

### Modified

- `backend/app/auth.py`
- `backend/app/database.py`
- `backend/app/main.py`
- `backend/app/routes/auth.py`
- `backend/app/schemas/asset.py`
- `backend/app/schemas/branch.py`
- `backend/app/schemas/credit.py`
- `backend/app/schemas/customer.py`
- `backend/app/schemas/expense.py`
- `backend/app/schemas/invoice.py`
- `backend/app/schemas/item.py`
- `backend/app/schemas/job.py`
- `backend/app/schemas/quotation.py`
- `backend/app/schemas/settings.py`
- `backend/migrations/env.py`
- `backend/requirements.txt`
- `backend/tests/rehearse_migration.py`
- `backend/tests/test_company_isolation.py`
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
- `frontend/components/invoice/[id]/page.tsx`
- `frontend/components/invoice/page.tsx`
- `frontend/components/layout/Sidebar.tsx`
- `frontend/components/quotation/EditQuotationForm.tsx`
- `frontend/components/quotation/QuotationForm.tsx`
- `frontend/components/quotation/QuotationHeader.tsx`
- `frontend/components/quotation/QuotationItemsTable.tsx`
- `frontend/components/quotation/QuotationStatusActions.tsx`
- `frontend/lib/downloadFile.ts`

No files were deleted.
