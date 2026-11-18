# Multi-company upgrade

IES keeps its password file, active sessions, document numbers, and PDF letterhead. Other companies use their own login code and password. Each invoice keeps its quotation suffix, including historical revision suffixes. Two companies can both issue invoice 1001.

## Rehearsal

From the isolated backend directory, install requirements.txt in a dedicated Python environment. Run `python tests/rehearse_migration.py PATH_TO_IES_DB`. It makes a temporary SQLite backup using a read-only source, checks the original business values and IES ownership, and runs Alembic twice. Install httpx and run `python -m unittest discover -s tests` for the two-company API checks.

## Localhost rollout

Schedule a maintenance window. Stop both services and imports. Keep a dated backup of the old application, database with any WAL files, backend/auth_config.json, storage, import files and PDF runtime. Verify a restored backup opens, passes SQLite integrity checking, and serves an IES login and a historical invoice before cutover.

From the new backend directory with the intended SQLite file and existing password file in place, run `python create_database.py` (equivalent to `alembic upgrade head`). The database path defaults to infinity_erp.db in the working directory and can be overridden with INFINITY_DATABASE_URL. Start the matching frontend and backend. Check an IES login, dashboard totals, historical quotation and invoice PDFs before admitting new entries.

For rollback before reopening, stop the services and restore the verified application, database and credential file together. If staff have entered new records, preserve the upgraded database before recovery. Restoring an earlier backup alone would discard those entries.

Use the Phase 2 versions of the three Python utilities in the import folder. Each operates on IES only. Preserve the original Excel files separately when updating that folder.

## Additional companies

From backend, run `python set_password.py --company ACME --name "Acme Engineering"`. Enter the password at the prompt. The code identifies the company at login and prefixes its new quotations. Repeating the command for the same code rotates only that company's password. The existing `python set_password.py` command manages the IES password.
