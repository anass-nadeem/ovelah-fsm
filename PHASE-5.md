# Phase 5 mobile usability

The application keeps one layout and one workflow for each screen. At narrow widths, the main navigation opens in a drawer, business tables show labelled cards, and quotation or invoice line items stack their controls. Desktop width keeps the standard data tables. Common form controls and actions are easier to tap on phones.

The mobile drawer closes through its button, Escape or navigation. The current page is marked in navigation. Form labels point to their controls, long values wrap in cards, and the item search can be tapped or dismissed from the keyboard.

Invoice creation starts from an approved quotation. The **Create Invoice** link and the existing `/invoices/new` address open the approved quotations list. The old direct-entry form called an API route that was never implemented.

## Verification

| Check | Result |
|---|---|
| Edge layout and touch emulation | Passed at 360, 390, 430, 768, 1024 and 1440 pixels. The tested pages fit each viewport. Card rows become table rows on desktop. |
| Mobile workflow | Passed at 360 pixels for keyboard navigation, client search, record creation, quotation item selection, invoice generation and job photo upload. |
| Frontend lint and production build | Passed. |
| Backend regression suite | Five tests passed for the existing account, tenant, branding and document workflows. |
| Desktop browser regression | Passed owner, office and technician checks, branding, photo upload and Windows PDF generation. The PDF run used workspace scratch space because the Windows system drive was full. |

Run the production Next.js build and lint in the isolated frontend. In the backend, run `python tests/browser_staff.py --mobile` with Playwright and Edge installed. The test starts disposable loopback servers and a sample database. Its 360-pixel workflow creates a client, branch, job, quotation, invoice, expense and asset and uploads a sample job photo. It also checks the mobile navigation focus, search, item picker and invoice entry link.

Physical iPhone and Android checks belong to the final acceptance review. Verify their native keyboard, image picker and PDF handoff there.

## Data and rollout

There is no database migration in this phase. Use the previous Phase 4 frontend and its matching API and database if a rollout needs to be reversed. Keep the IES daily installation and separate acceptance copy available until the planned review.

## File inventory

3 files added and 29 modified. No files were deleted.

### Created

- `PHASE-5.md`
- `backend/tests/browser_mobile.py`
- `frontend/components/shared/MobileCell.tsx`

### Modified

- `ROADMAP.md`
- `backend/tests/browser_staff.py`
- `frontend/app/account/page.tsx`
- `frontend/app/assets/page.tsx`
- `frontend/app/balances/page.tsx`
- `frontend/app/branches/page.tsx`
- `frontend/app/clients/page.tsx`
- `frontend/app/credits/page.tsx`
- `frontend/app/expenses/page.tsx`
- `frontend/app/globals.css`
- `frontend/app/invoices/[id]/edit/page.tsx`
- `frontend/app/invoices/[id]/page.tsx`
- `frontend/app/invoices/new/page.tsx`
- `frontend/app/invoices/page.tsx`
- `frontend/app/items/page.tsx`
- `frontend/app/jobs/[id]/page.tsx`
- `frontend/app/jobs/new/page.tsx`
- `frontend/app/jobs/page.tsx`
- `frontend/app/login/page.tsx`
- `frontend/app/page.tsx`
- `frontend/app/quotations/[id]/edit/page.tsx`
- `frontend/app/quotations/[id]/page.tsx`
- `frontend/app/quotations/new/page.tsx`
- `frontend/app/quotations/page.tsx`
- `frontend/app/settings/page.tsx`
- `frontend/app/users/page.tsx`
- `frontend/components/layout/Sidebar.tsx`
- `frontend/components/quotation/QuotationHeader.tsx`
- `frontend/components/quotation/QuotationItemsTable.tsx`
