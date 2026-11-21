from contextlib import closing
import sqlite3
from unittest import TestCase

from migrate_ies import MigrationError, restore_branches


class TransferTests(TestCase):
    def test_missing_branch_requires_matching_snapshots_and_preserves_reference(self):
        with closing(sqlite3.connect(":memory:")) as source:
            source.executescript("""
                CREATE TABLE branches (id INTEGER PRIMARY KEY, customer_id INTEGER, name TEXT, company_id INTEGER);
                CREATE TABLE customers (id INTEGER PRIMARY KEY, company_id INTEGER);
                CREATE TABLE quotations (branch_id INTEGER REFERENCES branches(id), customer_id INTEGER,
                                         branch_name TEXT, company_id INTEGER);
                CREATE TABLE invoices (branch_id INTEGER REFERENCES branches(id), customer_id INTEGER,
                                       branch_name TEXT, company_id INTEGER);
                INSERT INTO customers VALUES (1,1);
                INSERT INTO quotations VALUES (2,1,'Existing site',1);
                INSERT INTO invoices VALUES (2,1,'Other site',1);
            """)
            with self.assertRaises(MigrationError):
                restore_branches(source)
            self.assertIsNone(source.execute("SELECT id FROM branches").fetchone())
            source.execute("UPDATE invoices SET branch_name = 'Existing site'")
            self.assertEqual(restore_branches(source), 1)
            self.assertEqual(source.execute("SELECT * FROM branches").fetchall(), [(2, 1, "Existing site", 1)])
            self.assertEqual(restore_branches(source), 0)
