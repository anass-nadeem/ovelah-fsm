"""Run from backend: python -m unittest discover -s tests -v. Uses disposable databases only."""
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timedelta
from decimal import Decimal
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from fastapi import HTTPException
from fastapi.testclient import TestClient
from sqlalchemy import create_engine, select
from sqlalchemy.orm import Session

from app import main
from app.auth import require_auth
from app.database import Base, get_db
from app.models import Invoice, Item, Quotation, RecordHistory
from app.services.quotation_service import sync_invoice


class QuotationWorkflowTests(TestCase):
    def setUp(self):
        self.directory = self.enterContext(TemporaryDirectory())
        self.engine = create_engine("sqlite:///" + str(Path(self.directory) / "test.db"),
                                    connect_args={"check_same_thread": False, "timeout": 15})
        self.addCleanup(self.engine.dispose)
        Base.metadata.create_all(self.engine)
        self.enterContext(patch.object(main, "engine", self.engine))
        main.app.dependency_overrides[get_db] = self.database
        main.app.dependency_overrides[require_auth] = lambda: None
        self.addCleanup(main.app.dependency_overrides.clear)
        self.client = self.enterContext(TestClient(main.app))

    def database(self):
        with Session(self.engine, autoflush=False) as db:
            yield db

    def post(self, path, body):
        response = self.client.post(path, json=body)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def quote(self, **changes):
        return self.post("/quotations/", {
            "quotation_date": "2026-12-01", "customer_name": "Sample Customer", "branch_name": "Sample Branch",
            "items": [{"description": "Custom service", "qty": "2", "uom": "ea", "unit_rate": "10.25"}],
            **changes,
        })

    def status(self, resource, record_id, status):
        response = self.client.patch(f"/{resource}/{record_id}/status", json={
            "status": status, "comment": "  Approved by the customer  ",
        })
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def invoice(self, quote):
        self.status("quotations", quote["id"], "Approved")
        return self.post("/invoices/", {"quotation_id": quote["id"], "invoice_date": "2026-12-02"})

    def edit(self, quote, **changes):
        return self.client.put(f"/quotations/{quote['id']}", json={
            "quotation_date": quote["date"], "customer_name": quote["customer_name"],
            "branch_name": quote["branch_name"], "revision_description": "Customer changed the scope",
            "items": [{key: item[key] for key in ("item_id", "description", "qty", "uom", "unit_rate")}
                      for item in quote["items"]], **changes,
        })

    def test_custom_items_are_saved_reused_and_keep_existing_rates(self):
        quote = self.quote(items=[
            {"description": "  Custom service  ", "qty": 1, "uom": " ea ", "unit_rate": "10.25"},
            {"description": "custom SERVICE", "qty": 2, "uom": "EA", "unit_rate": "20.50"},
        ])
        items = self.client.get("/items/").json()
        self.assertEqual(len(items), 1)
        self.assertEqual(items[0]["description"], "Custom service")
        self.assertEqual(Decimal(items[0]["default_rate"]), Decimal("10.25"))
        self.assertEqual([row["item_id"] for row in quote["items"]], [items[0]["id"]] * 2)
        response = self.edit(quote, items=[{
            "item_id": items[0]["id"], "description": "A new description", "qty": 1,
            "uom": "hour", "unit_rate": "45.75",
        }])
        self.assertEqual(response.status_code, 200, response.text)
        self.assertNotEqual(response.json()["items"][0]["item_id"], items[0]["id"])
        self.assertEqual(len(self.client.get("/items/").json()), 2)
        self.assertEqual(Decimal(self.client.get(f"/items/{items[0]['id']}").json()["default_rate"]), Decimal("10.25"))
        # Item prices and history belong to this installation's database, with no global cache.
        other = create_engine("sqlite:///" + str(Path(self.directory) / "other.db"))
        try:
            Base.metadata.create_all(other)
            with Session(other) as db:
                self.assertEqual(db.scalars(select(Item)).all(), [])
        finally:
            other.dispose()

    def test_quotation_edit_synchronizes_invoice_and_visible_history(self):
        quote = self.quote()
        invoice = self.invoice(quote)
        self.status("invoices", invoice["id"], "Paid")
        response = self.edit(quote, customer_name="Revised customer", branch_name="Revised branch",
            assigned_by="Office", pr_number="PR-REVISED", subject="Revised scope", payment_terms="Seven days",
            items=[{"description": "Replacement service", "qty": "3", "uom": "hour", "unit_rate": "12.50"}])
        self.assertEqual(response.status_code, 200, response.text)
        updated = self.client.get(f"/invoices/{invoice['id']}").json()
        for field in ("id", "invoice_number", "invoice_date", "created_at", "quotation_id"):
            self.assertEqual(updated[field], invoice[field])
        self.assertEqual(updated["status"], "Paid")
        self.assertEqual(updated["customer_name"], "Revised customer")
        self.assertEqual(updated["branch_name"], "Revised branch")
        self.assertEqual(updated["pr_number"], "PR-REVISED")
        self.assertEqual(updated["payment_terms"], "Seven days")
        self.assertEqual(Decimal(updated["total_amount"]), Decimal("37.50"))
        self.assertEqual(updated["items"][0]["description"], "Replacement service")
        history = self.client.get(f"/history/invoices/{invoice['id']}").json()
        self.assertEqual(history[0]["action"], "quotation_updated")
        self.assertIn(quote["reference_number"], history[0]["comment"])
        self.assertIn("revision 1", history[0]["comment"])
        self.assertIn("Customer changed the scope", history[0]["comment"])
        with patch("app.services.pdf_service._render_pdf_bytes", side_effect=lambda html: html.encode()):
            pdf = self.client.get(f"/invoices/{invoice['id']}/pdf")
            self.assertEqual(pdf.status_code, 200)
            self.assertIn("Replacement service", pdf.text)
            self.assertIn("37.50", pdf.text)
            self.assertIn("Updated because quotation", pdf.text)
            self.assertNotIn("Customer changed the scope", pdf.text)
            self.assertNotIn("Payment status remains", pdf.text)
            self.assertEqual(self.client.get(f"/invoices/{invoice['id']}/receiving-pdf").status_code, 200)

    def test_failed_edit_rolls_back_catalogue_quotation_invoice_and_history(self):
        quote = self.quote()
        invoice = self.invoice(quote)
        before = self.client.get(f"/invoices/{invoice['id']}").json()
        response = self.edit(quote, items=[
            {"description": "Must roll back", "qty": 1, "uom": "ea", "unit_rate": 99},
            {"item_id": 99999, "description": "Missing", "qty": 1, "uom": "ea", "unit_rate": 1},
        ])
        self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(len(self.client.get("/items/").json()), 1)
        self.assertEqual(self.client.get(f"/invoices/{invoice['id']}").json(), before)
        self.assertEqual(self.client.get(f"/quotations/{quote['id']}/revisions").json(), [])
        self.assertEqual(self.client.get(f"/history/invoices/{invoice['id']}").json(), [])

    def test_manual_status_changes_require_comments_on_every_route(self):
        quote = self.quote()
        invoice = self.invoice(quote)
        customer = self.post("/customers/", {"name": "Customer"})
        branch = self.post("/branches/", {"customer_id": customer["id"], "name": "Branch"})
        job = self.post("/jobs/", {"branch_id": branch["id"]})
        credit = self.post("/credits/", {"direction": "Receivable", "party_name": "Customer", "amount": 5,
                                        "date": "2026-12-01"})
        for resource, row, target, method, path in (
            ("quotations", quote, "Rejected", "patch", f"/quotations/{quote['id']}/status"),
            ("invoices", invoice, "Sent", "patch", f"/invoices/{invoice['id']}/status"),
            ("jobs", job, "Completed", "put", f"/jobs/{job['id']}"),
            ("credits", credit, "Settled", "put", f"/credits/{credit['id']}"),
        ):
            request = getattr(self.client, method)
            for comment in (None, "   ", "x" * 2001):
                body = {"status": target}
                if comment is not None:
                    body["comment"] = comment
                self.assertEqual(request(path, json=body).status_code, 422, (resource, comment))
            response = request(path, json={"status": target, "comment": "  A real reason  "})
            self.assertEqual(response.status_code, 200, response.text)
            entry = self.client.get(f"/history/{resource}/{row['id']}").json()[0]
            self.assertEqual(entry["comment"], "A real reason")
            self.assertEqual(entry["new_status"], target)
            self.assertEqual(datetime.fromisoformat(entry["created_at"]).utcoffset(), timedelta(0))
        # Unrelated job edits do not require a status comment.
        self.assertEqual(self.client.put(f"/jobs/{job['id']}", json={"pr_number": "PR-1"}).status_code, 200)
        self.assertEqual(self.client.put(f"/jobs/{job['id']}", json={"status": "invalid", "comment": "Reason"}).status_code, 422)

    def test_failure_after_invoice_sync_rolls_back_all_changes(self):
        quote = self.quote()
        invoice = self.invoice(quote)
        before_quote = self.client.get(f"/quotations/{quote['id']}").json()
        before_invoice = self.client.get(f"/invoices/{invoice['id']}").json()
        def interrupted(db, quotation, revision, comment):
            sync_invoice(db, quotation, revision, comment)
            db.flush()
            raise HTTPException(422, "Simulated save interruption")
        with patch("app.routes.quotations.sync_invoice", side_effect=interrupted):
            result = self.edit(quote, customer_name="Must roll back", items=[{
                "description": "Uncommitted service", "qty": 2, "uom": "ea", "unit_rate": 75,
            }])
        self.assertEqual(result.status_code, 422)
        self.assertEqual(self.client.get(f"/quotations/{quote['id']}").json(), before_quote)
        self.assertEqual(self.client.get(f"/invoices/{invoice['id']}").json(), before_invoice)
        self.assertEqual(self.client.get(f"/history/invoices/{invoice['id']}").json(), [])
        self.assertEqual(len(self.client.get("/items/").json()), 1)

    def test_concurrent_quotes_share_one_catalogue_entry_and_unique_numbers(self):
        with ThreadPoolExecutor(max_workers=4) as workers:
            quotes = list(workers.map(lambda _: self.quote(), range(4)))
        self.assertEqual(len({q["reference_number"] for q in quotes}), 4)
        self.assertEqual(len(self.client.get("/items/").json()), 1)

    def test_history_authentication_and_deletion_do_not_leak_reused_ids(self):
        quote = self.quote()
        self.status("quotations", quote["id"], "Approved")
        main.app.dependency_overrides.pop(require_auth)
        try:
            self.assertEqual(self.client.get(f"/history/quotations/{quote['id']}").status_code, 401)
        finally:
            main.app.dependency_overrides[require_auth] = lambda: None
        self.assertEqual(self.client.get("/history/quotations/99999").status_code, 404)
        self.assertEqual(self.client.get("/history/users/1").status_code, 422)
        self.assertEqual(self.client.delete(f"/quotations/{quote['id']}").status_code, 200)
        with Session(self.engine) as db:
            self.assertEqual(db.scalars(select(RecordHistory)).all(), [])
        new = self.quote()
        self.assertEqual(self.client.get(f"/history/quotations/{new['id']}").json(), [])

    def test_additive_startup_preserves_existing_business_rows(self):
        quote = self.quote()
        invoice = self.invoice(quote)
        with Session(self.engine) as db:
            before = (db.get(Quotation, quote["id"]).total_amount, db.get(Invoice, invoice["id"]).invoice_number)
        RecordHistory.__table__.drop(self.engine)
        with TestClient(main.app):
            with Session(self.engine) as db:
                self.assertEqual((db.get(Quotation, quote["id"]).total_amount,
                                  db.get(Invoice, invoice["id"]).invoice_number), before)
                self.assertEqual(db.scalars(select(RecordHistory)).all(), [])

    def test_invalid_lines_do_not_create_catalogue_records(self):
        for line in (
            {"description": "  ", "qty": 1, "uom": "ea", "unit_rate": 1},
            {"description": "Bad", "qty": 0, "uom": "ea", "unit_rate": 1},
            {"description": "Bad", "qty": 1, "uom": "", "unit_rate": 1},
            {"description": "Bad", "qty": 1, "uom": "ea", "unit_rate": -1},
        ):
            response = self.client.post("/quotations/", json={"quotation_date": "2026-12-01",
                "customer_name": "Customer", "branch_name": "Branch", "items": [line]})
            self.assertEqual(response.status_code, 422, response.text)
        self.assertEqual(self.client.get("/items/").json(), [])
