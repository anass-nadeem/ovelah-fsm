"""
One-time migration: adds customer_id/branch_id link columns to
quotations and invoices, and a requires_pr_number flag to customers -
then backfills the new columns on existing rows by matching their
stored customer_name/branch_name text against the real Customer/
Branch records.

Run this optional IES-only backfill after the Alembic upgrade.

Safe to re-run - it only adds columns that don't already exist yet,
and only links rows that aren't already linked.

Usage (from the backend/ folder):
    python ../import/add_client_links.py
"""

import sqlite3
from pathlib import Path

DB_PATH = (
    Path(__file__).resolve().parent.parent
    / "backend"
    / "infinity_erp.db"
)


def column_exists(cur, table, column):
    cur.execute(f"PRAGMA table_info({table})")
    return any(row[1] == column for row in cur.fetchall())


def add_column_if_missing(cur, table, column, coltype):
    if column_exists(cur, table, column):
        print(f"  {table}.{column} already exists - skipping.")
        return

    cur.execute(
        f"ALTER TABLE {table} ADD COLUMN {column} {coltype}"
    )

    print(f"  Added {table}.{column}")


def main():
    if not DB_PATH.exists():
        print(f"Database not found at {DB_PATH}")
        return

    con = sqlite3.connect(str(DB_PATH))
    con.execute("PRAGMA foreign_keys=ON")
    cur = con.cursor()
    if not column_exists(cur, "quotations", "company_id"):
        con.close()
        raise RuntimeError("Upgrade with Alembic before running the IES link backfill.")

    print("Step 1: Adding new columns (safe to re-run)")
    add_column_if_missing(
        cur, "quotations", "customer_id",
        "INTEGER REFERENCES customers(id)",
    )
    add_column_if_missing(
        cur, "quotations", "branch_id",
        "INTEGER REFERENCES branches(id)",
    )
    add_column_if_missing(
        cur, "invoices", "customer_id",
        "INTEGER REFERENCES customers(id)",
    )
    add_column_if_missing(
        cur, "invoices", "branch_id",
        "INTEGER REFERENCES branches(id)",
    )
    add_column_if_missing(
        cur, "customers", "requires_pr_number",
        "BOOLEAN NOT NULL DEFAULT 1",
    )
    con.commit()
    print()

    print("Step 2: Checking what can be linked automatically")
    print()

    # --- Quotations: match stored customer_name/branch_name text
    # against the real Customer/Branch tables ---
    cur.execute(
        """
        SELECT id, reference_number, customer_name, branch_name
        FROM quotations
        WHERE company_id = 1 AND customer_id IS NULL
        """
    )
    unlinked_quotations = cur.fetchall()

    quotation_matches = []
    quotation_unmatched = []

    for qid, ref, cust_name, branch_name in unlinked_quotations:
        cur.execute(
            "SELECT id FROM customers WHERE company_id = 1 AND name = ?",
            (cust_name,),
        )
        cust_row = cur.fetchone()

        if not cust_row:
            quotation_unmatched.append(
                (qid, ref, f"no customer named {cust_name!r}")
            )
            continue

        customer_id = cust_row[0]

        cur.execute(
            "SELECT id FROM branches WHERE company_id = 1 AND name = ? AND customer_id = ?",
            (branch_name, customer_id),
        )
        branch_row = cur.fetchone()

        if not branch_row:
            quotation_unmatched.append(
                (
                    qid, ref,
                    f"customer matched, but no branch named "
                    f"{branch_name!r} under that customer",
                )
            )
            continue

        quotation_matches.append(
            (qid, customer_id, branch_row[0])
        )

    print(
        f"Quotations: {len(quotation_matches)} can be linked "
        f"automatically, {len(quotation_unmatched)} could not be matched."
    )

    if quotation_unmatched:
        print(
            "  Unmatched (left as-is - won't break anything, just "
            "won't have the new link until fixed manually):"
        )

        for qid, ref, reason in quotation_unmatched:
            print(f"    - quotation #{qid} ({ref}): {reason}")

    print()

    # --- Invoices: copy from their source quotation's link rather
    # than re-matching text independently, since that's more
    # reliable and keeps invoice/quotation links consistent ---
    cur.execute(
        """
        SELECT id, invoice_number, quotation_id
        FROM invoices
        WHERE company_id = 1 AND customer_id IS NULL
        """
    )
    unlinked_invoices = cur.fetchall()

    quotation_link_map = {
        qid: (cid, bid)
        for qid, cid, bid in quotation_matches
    }

    cur.execute(
        "SELECT id, customer_id, branch_id FROM quotations "
        "WHERE company_id = 1 AND customer_id IS NOT NULL"
    )

    for qid, cid, bid in cur.fetchall():
        quotation_link_map.setdefault(qid, (cid, bid))

    invoice_matches = []
    invoice_unmatched = []

    for iid, inum, quotation_id in unlinked_invoices:
        link = quotation_link_map.get(quotation_id)

        if not link:
            invoice_unmatched.append(
                (iid, inum, "source quotation isn't linked either")
            )
            continue

        invoice_matches.append((iid, link[0], link[1]))

    print(
        f"Invoices: {len(invoice_matches)} can be linked "
        f"automatically, {len(invoice_unmatched)} could not be matched."
    )

    if invoice_unmatched:
        print("  Unmatched:")

        for iid, inum, reason in invoice_unmatched:
            print(f"    - invoice #{iid} ({inum}): {reason}")

    print()

    if not quotation_matches and not invoice_matches:
        print("Nothing new to link. Done.")
        con.close()
        return

    print(
        f"About to link {len(quotation_matches)} quotation(s) and "
        f"{len(invoice_matches)} invoice(s) to their real customer/"
        f"branch records. This only fills in the new customer_id/"
        f"branch_id columns - nothing else about your existing data "
        f"changes."
    )

    answer = input("Type 'yes' to apply: ").strip().lower()

    if answer != "yes":
        print(
            "Cancelled - the new columns were added (harmless, "
            "empty until linked) but no linking was applied."
        )
        con.close()
        return

    for qid, cid, bid in quotation_matches:
        cur.execute(
            "UPDATE quotations SET customer_id = ?, branch_id = ? "
            "WHERE company_id = 1 AND id = ?",
            (cid, bid, qid),
        )

    for iid, cid, bid in invoice_matches:
        cur.execute(
            "UPDATE invoices SET customer_id = ?, branch_id = ? "
            "WHERE company_id = 1 AND id = ?",
            (cid, bid, iid),
        )

    con.commit()
    con.close()

    print(
        f"Done - linked {len(quotation_matches)} quotation(s) and "
        f"{len(invoice_matches)} invoice(s)."
    )


if __name__ == "__main__":
    main()
