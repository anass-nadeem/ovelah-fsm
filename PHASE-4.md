# Phase 4 company settings and documents

This work is in the separate `phase-4-company-settings` checkout. The Phase 3 IES acceptance copy remains available for staff testing.

## Try it in Edge

1. Double-click `Test-Branding.cmd`. The terminal prints a temporary password for the sample workspace.
2. Sign in as `owner@example.com` with company code `IES`. Open **Settings** and try a company name, colours, a logo, a quotation prefix and payment terms. Save document settings and upload images from their file controls.
3. Create a sample client, branch and quotation. Open the quotation PDF. Approve the quotation and generate an invoice. Change the company settings again and compare the original documents with a new quotation.
4. Sign in as `office@example.com` to check that settings are readable and that edits require an owner. Close the Edge tab to discard the sample workspace.

## Document rules

- The company owns its contact details, colours, logo, letterhead, stamp and signature. The PDF uses the letterhead when present and displays the logo alongside the company name when a letterhead is unavailable. IES retains its bundled assets unless the corresponding branding is customized.
- PNG and JPEG uploads are limited to 4 MiB and eight megapixels. The server re-encodes images and stores them outside the web root. Replacing or removing the active asset preserves the version referenced by existing documents.
- New quotations save a snapshot of presentation, default terms, numbering and tax settings. Invoices inherit the quotation snapshot and can receive separate default payment terms set before the quotation was created. Existing document numbers and amounts are preserved. The invoice number continues to include the quotation sequence.
- Tax is optional and disabled by default. For taxable quotes and invoices, line prices round to two decimal places and tax rounds on the document subtotal. In inclusive mode the net and tax components sum to the existing gross price. In exclusive mode tax is added to the subtotal. An edit uses the document's saved tax settings.
- The ledger uses one currency per company. Currency changes are blocked after the company has priced records, so balances cannot silently combine currencies. Existing IES records keep their PKR convention. The UK invoice and privacy policy review is part of Phase 7.

## Migration and rollback

Alembic revision `0003_document_settings` adds settings, asset references and document snapshot columns. It does not recalculate or renumber historical records. Existing IES documents follow the legacy layout when their snapshot is absent. Historical records from other companies retain the pre-upgrade PDF fallback.

Rehearse against online backups using `backend/tests/rehearse_migration.py`. Back up the database and the branding files under `storage/branding` together before any approved migration. Restore the matching pre-upgrade code, database and storage together if rollback is required. Preserve and reconcile any writes since the backup with the operator before switching databases.

## Acceptance

| Check | Result |
|---|---|
| Backend integration suite | Five passed. Covered company isolation, document snapshots, inclusive and exclusive tax, invoice edits, currency safety, and private branding images. |
| IES migration rehearsal | Both SQLite sources matched their business values after two upgrades on disposable copies. |
| Historical Windows PDFs | Six existing quotation, invoice and receiving PDFs matched page dimensions, extracted text, image contents and drawing instructions after image resource names were normalized. |
| Edge, lint and production build | Passed. Edge verified owner edits, office read-only settings, logo upload, tax display and branded PDF generation. |

Run backend integration tests, the frontend lint and build, then `backend/tests/browser_staff.py` with Playwright and Edge. The browser scenario uses temporary databases, synthetic names and private temporary uploads. Use `backend/tests/compare_ies_pdfs.py` with the Windows renderer, Phase 3 backend and the local IES source to compare historical PDFs without changing the source file. The comparison requires `pypdf` in the test environment.

Ask IES to approve changes to live tax, numbering, and branding after reviewing sample outputs. The Phase 3 staff workflow and Gmail delivery acceptance remain open.

## File inventory

9 files added and 35 modified. No files were deleted.

### Created

- `PHASE-4.md`
- `Test-Branding.cmd`
- `backend/app/models/document_presentation.py`
- `backend/app/services/brand_assets.py`
- `backend/app/services/document_settings.py`
- `backend/migrations/versions/0003_document_settings.py`
- `backend/tests/compare_ies_pdfs.py`
- `backend/tests/test_document_settings.py`
- `frontend/lib/documentDisplay.ts`

### Modified

- `ROADMAP.md`
- `backend/app/database.py`
- `backend/app/models/company_settings.py`
- `backend/app/models/invoice.py`
- `backend/app/models/quotation.py`
- `backend/app/routes/accounts.py`
- `backend/app/routes/invoices.py`
- `backend/app/routes/quotations.py`
- `backend/app/routes/settings.py`
- `backend/app/schemas/invoice.py`
- `backend/app/schemas/quotation.py`
- `backend/app/schemas/settings.py`
- `backend/app/services/pdf_service.py`
- `backend/app/templates/invoice.html`
- `backend/app/templates/quotation.html`
- `backend/app/templates/receiving.html`
- `backend/tests/browser_staff.py`
- `frontend/app/api/staff/[...segments]/route.ts`
- `frontend/app/assets/page.tsx`
- `frontend/app/balances/page.tsx`
- `frontend/app/credits/page.tsx`
- `frontend/app/expenses/page.tsx`
- `frontend/app/invoices/[id]/page.tsx`
- `frontend/app/invoices/page.tsx`
- `frontend/app/page.tsx`
- `frontend/app/quotations/[id]/page.tsx`
- `frontend/app/quotations/page.tsx`
- `frontend/app/settings/page.tsx`
- `frontend/components/auth/AuthGate.tsx`
- `frontend/components/invoice/EditInvoiceForm.tsx`
- `frontend/components/layout/Sidebar.tsx`
- `frontend/components/quotation/EditQuotationForm.tsx`
- `frontend/components/quotation/QuotationForm.tsx`
- `frontend/components/quotation/QuotationSummary.tsx`
- `frontend/lib/identity.tsx`
