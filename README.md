# ovelah-fsm

The root `backend/` and `frontend/` directories are the existing single-company Infinity
installation. The `.ovelah-phase*` directories contain separate development versions of
the multi-company Ovelah platform.

## Quotation and status changes

- Saving a quotation creates missing catalogue items with their description, unit and
  quoted rate. Matching descriptions and units reuse the existing item without changing
  its default rate. This runs on both quotation creation and editing.
- Editing a quotation updates its linked invoice's shared details, lines and total in
  the same database transaction. The invoice number, invoice date and payment status are
  preserved. Direct invoice edits can therefore be replaced by a later quotation edit.
- The invoice screen shows the quotation reference, revision, revision comment, old/new
  total and retained payment status explaining the automatic update. The PDF carries a
  short quotation-update notice; internal comments remain in the portal.
- Manual quotation, invoice, job and credit status changes require a nonblank comment.
  Each record's history keeps the comment, previous/new status and UTC timestamp.
  The existing shared login cannot identify individual staff members.

Restart the matching backend and frontend together after the normal backup procedure.
The backend creates the new `record_history` table at startup if missing; it does not
alter existing tables, renumber documents or backfill old records. Rollback to the previous
code can leave this additional table in place. Preserve any business writes made after
upgrading rather than restoring an older database over them.

These changes apply to the selected root installation. The separate multi-company phase
code has not been modified or deployed.

## Verification

From `backend/`, run `python -m unittest discover -s tests -v` with `httpx` installed.
Tests use temporary databases and include rollback, concurrent item/quotation creation,
invoice synchronization, history authentication and comment enforcement.

From `frontend/`, run `node_modules/.bin/tsc --noEmit --incremental false`.

The optional `backend/tests/browser_quotation_workflow.py` requires Playwright and Edge.
It builds a temporary frontend and starts isolated servers using synthetic data. For an
offline build, pass `--offline-fonts PATH_TO_FONT_FIXTURES`, pointing to a directory with
`inter-latin.woff2` and `space-grotesk-latin.woff2`. This uses Next's test font-response hook;
the application's normal Google Fonts configuration is unchanged. No production database,
credentials, running server or existing frontend build is used by this browser test.
