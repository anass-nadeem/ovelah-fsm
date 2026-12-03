# Phase 7 UK invoicing and privacy readiness

## UK invoice configuration

The UK invoice workflow is opt-in per company. Set GBP, the company time zone, the document date format, the registered supplier name and address, and the VAT registration number. A registered company selects inclusive or exclusive pricing and a default rate. Line items can override that rate, including zero-rated lines. A company without a VAT registration can use the same GBP and UK date settings with tax disabled.

Registered quotation and invoice PDFs show the line VAT rate and the net amount. A VAT invoice records the customer's billing address, the tax point and the issue date. It uses a company-specific invoice sequence. The supplier details, rates and totals remain with the document after settings change. Issued VAT invoices are preserved as issued. The app applies GBP throughout this workflow, including to the VAT total. [HMRC VAT Notice 700, invoice and tax-point requirements](https://www.gov.uk/guidance/vat-guide-notice-700) · [Current UK VAT rates](https://www.gov.uk/vat-rates)

This phase supports full domestic GBP invoices with standard, reduced and zero-rated lines. Separate handling of exempt supplies, domestic reverse-charge work, amendments to issued invoices through VAT credit notes, and foreign-currency VAT invoices require further workflow support and accountant review. The app records the tax point entered by staff because the correct date depends on the transaction. [HMRC tax-point guidance](https://www.gov.uk/vat-record-keeping/vat-invoices) · [HMRC construction reverse-charge guidance](https://www.gov.uk/guidance/vat-domestic-reverse-charge-for-building-and-construction-services)

## Migration and verification

Alembic revision `0004_vat_line_rates` adds a nullable decimal rate to quotation and invoice items. Supplier registration, customer billing address, tax point and time zone use the existing document snapshots. Existing rows retain their stored totals and use the existing layout when a VAT registration is absent. Apply the migration to a verified copy first. Restore the matching pre-upgrade database snapshot to roll back.

The browser rehearsal used a synthetic UK owner at 390 px. It configured UK settings, generated and edited a mixed-rate invoice, issued it, and checked the rendered PDF for the billing address, tax point, registration and totals. A fixed-date timezone check confirmed London summer time can move the default document date into the next day. Backend tests cover inclusive and exclusive totals, tenant isolation, zero-rated lines, invoice numbering, UK-only validation and IES defaults.

All 14 backend tests passed on SQLite and PostgreSQL 17.12. An IES copy passed transfer using the new Alembic revision. Six historical IES PDFs matched the Phase 6 version for page size, text, drawing instructions and images. Frontend lint, TypeScript and a production build passed. The Linux Docker rehearsal created and rendered a synthetic VAT invoice through the HTTPS gateway with the restricted PostgreSQL application role. [Phase 6 rehearsal](PHASE-6.md)

## UK privacy review

| Area | Current implementation and open operational decisions |
|---|---|
| Personal data and access | The ERP holds account names and addresses, business contacts, billing addresses and job photos. Named accounts, tenant scoping, job assignment and activity records support restricted access. Keep each company's account and processing purpose documented. |
| Retention | Confirm the retention period and purpose for each data category, including invoices, staff activity, job photos and encrypted backups. Invoicing retention must account for the applicable tax record duties. |
| Access and export | Database backups serve operator recovery. A dedicated tenant-level personal-data export workflow remains open. Until provided, a verified request needs an authorized, tenant-scoped extraction and documented handover. |
| Deletion and account changes | Deactivation revokes access and sessions. A deletion request needs review of related financial records, assets, audit records and backup expiry. Agree how to record the decision and handle data that must be retained. |
| Vendors and transfers | Confirm the live region, access from Pakistan if applicable, the hosting and storage arrangements, email and backup providers, and the authorized subprocessors. The actual legal roles depend on the processing purposes. Review the processor contract and any applicable transfer arrangements with UK counsel. |
| Privacy notice | Base the published notice on the approved data inventory, roles, retention, region, subprocessors and request contact. Hosting and compliance statements depend on the actual deployed arrangements. |

These are product and operating notes for the launch review. Review contracts, retention, data subject request handling and any transfer mechanism with qualified advisers. [UK data protection overview](https://www.gov.uk/data-protection) · [UK GDPR Article 28](https://www.legislation.gov.uk/eur/2016/679/article/28) · [HMRC VAT records](https://www.gov.uk/vat-record-keeping/vat-invoices)

## Public website

The homepage, security, privacy and terms pages returned HTTP 200 during direct checks on 1 December 2026. Public copy places application data in Japan on Cloudflare. The privacy and terms pages also describe Cloudflare as the sole processing provider. The privacy page contains an unresolved email-provider note and bracketed dates. The source is in `E:\ovelah`, including `app/page.tsx`, `app/security/page.tsx`, `app/privacy/page.tsx` and `app/terms/page.tsx`. [Homepage](https://ovelah.com/) · [Security](https://ovelah.com/security) · [Privacy](https://ovelah.com/privacy) · [Terms](https://ovelah.com/terms)

Verified staging uses Oracle compute and private Object Storage in `uk-london-1`, Brevo transactional email, and an independent encrypted backup on the operator's Windows PC. The operator approved 7 daily, 4 weekly and 3 monthly backup snapshots and failure alerts. The public hosting and provider descriptions need reconciliation with the approved production deployment. Confirm the PC backup's physical location and operational access arrangements during the privacy review.

The deployment budget check identified the original E5 VM as paid compute. Its A1 replacement has passed native ARM64 application and backup verification in London, and the operator approved the staging switch. Direct DNS is verified, and the operator confirmed the original E5 is Stopped in Oracle Console. The production cutover decision remains open. Final production hosting statements and policy publication follow those decisions. The technical review supplies deployment facts for the existing legal review.

## Files

### Added

- `PHASE-7.md`, `backend/app/schemas/vat.py`, `backend/migrations/versions/0004_vat_line_rates.py`, `backend/tests/test_uk_vat.py`, and `frontend/components/invoice/VatInvoiceFields.tsx`

### Modified

- `ROADMAP.md`, `backend/requirements.txt`, `backend/app/models/document_presentation.py`, `backend/app/models/invoice.py`, and `backend/app/models/quotation.py`
- `backend/app/routes/accounts.py`, `backend/app/routes/invoices.py`, `backend/app/routes/quotations.py`, and `backend/app/routes/settings.py`
- `backend/app/schemas/invoice.py`, `backend/app/schemas/quotation.py`, `backend/app/schemas/settings.py`, `backend/app/services/document_settings.py`, and `backend/app/services/pdf_service.py`
- `backend/app/templates/invoice.html` and `backend/app/templates/quotation.html`
- `frontend/app/credits/page.tsx`, `frontend/app/expenses/page.tsx`, `frontend/app/invoices/[id]/page.tsx`, `frontend/app/jobs/new/page.tsx`, `frontend/app/quotations/[id]/page.tsx`, and `frontend/app/settings/page.tsx`
- `frontend/components/invoice/EditInvoiceForm.tsx`, `frontend/components/quotation/EditQuotationForm.tsx`, `frontend/components/quotation/QuotationForm.tsx`, `frontend/components/quotation/QuotationItemsTable.tsx`, `frontend/components/quotation/QuotationStatusActions.tsx`, and `frontend/components/quotation/QuotationSummary.tsx`
- `frontend/lib/documentDisplay.ts` and `frontend/lib/identity.tsx`

### Deleted

None.
