from decimal import Decimal
from io import BytesIO
from pathlib import Path
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from PIL import Image
from sqlalchemy.orm import Session

from app import accounts, database
from app.models import Company
from app.services import brand_assets
import test_company_isolation as baseline


class DocumentSettingsTests(TestCase):
    def setUp(self):
        folder = self.enterContext(TemporaryDirectory())
        self.client = self.enterContext(baseline.CompanyIsolation.enter_contexts(folder))
        self.enterContext(patch.object(brand_assets, "ROOT", Path(folder) / "branding"))
        with Session(database.engine) as db, db.begin():
            db.add(Company(code="TEST", name="Sample Engineering"))
        self.test = self.sign_in("TEST")
        self.ies = self.sign_in("IES")

    def sign_in(self, code):
        email = "owner@example.com"
        password = "A disposable test password!"
        accounts.first_owner(code, "Sample Owner", email, password)
        session = self.client.post("/auth/staff/login", json={
            "company": code, "email": email, "password": password,
        }).json()["session"]
        return {"Authorization": "Session " + session}

    def settings(self, **options):
        response = self.client.put("/settings/", headers=self.test, json=options)
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def quote(self, auth=None, rate="100"):
        response = self.client.post("/quotations/", headers=auth or self.test, json={
            "quotation_date": "2026-01-23", "customer_name": "Customer", "branch_name": "Branch",
            "items": [{"description": "Site visit", "qty": 1, "uom": "ea", "unit_rate": rate}],
        })
        self.assertEqual(response.status_code, 200, response.text)
        return response.json()

    def test_settings_are_scoped_snapshotted_and_applied_to_invoices(self):
        client = self.client
        self.settings(company_name="Sample Supplier", address="Sample Address", document_settings={
            "currency": "GBP", "date_format": "iso", "tax_label": "VAT", "tax_mode": "exclusive",
            "tax_rate": 20, "quote_prefix": "QUOTE", "invoice_prefix": "INV",
            "quote_payment_terms": "30 days", "invoice_payment_terms": "14 days",
            "primary_colour": "#124370", "secondary_colour": "#abcdef",
        })
        self.assertEqual(client.get("/me", headers=self.test).json()["company_name"], "Sample Supplier")
        self.assertNotEqual(client.get("/me", headers=self.ies).json()["company_name"], "Sample Supplier")
        image = BytesIO()
        Image.new("RGBA", (3, 3), "red").save(image, format="PNG")
        upload = client.put("/settings/branding/signature", headers={**self.test, "Content-Type":"image/png"},
                            content=image.getvalue())
        self.assertEqual(upload.json()["brand_assets"], ["signature"])
        self.assertEqual(client.get("/settings/branding/signature", headers=self.ies).status_code, 404)
        self.assertEqual(client.put("/settings/branding/logo", headers={**self.test,"Content-Type":"image/png"},
                                    content=b"invalid").status_code, 422)
        draft = self.quote(rate="100.05")
        self.assertEqual(draft["reference_number"], "QUOTE/1001")
        self.assertEqual(Decimal(draft["total_amount"]), Decimal("120.06"))
        self.assertEqual(draft["payment_terms"], "30 days")
        self.assertEqual(draft["net_amount"], "100.05")
        self.assertEqual(draft["tax_amount"], "20.01")
        self.assertNotIn("document_snapshot", draft)
        qid = draft["id"]
        self.assertEqual(client.delete("/settings/branding/signature", headers=self.test).status_code, 200)
        self.settings(company_name="New Supplier", document_settings={
            "tax_mode": "inclusive", "tax_rate": 5, "invoice_payment_terms": "7 days",
        })
        currency = client.put("/settings/", headers=self.test, json={"document_settings":{"currency":"USD"}})
        self.assertEqual(currency.status_code, 409)
        self.assertEqual(client.patch(f"/quotations/{qid}/status", headers=self.test,
                                       json={"status":"Approved"}).status_code, 200)
        invoice = client.post("/invoices/", headers=self.test,
                              json={"invoice_date":"2026-01-24","quotation_id":qid}).json()
        self.assertEqual(invoice["invoice_number"], "INV-1001")
        self.assertEqual(Decimal(invoice["total_amount"]), Decimal("120.06"))
        self.assertEqual(invoice["currency"], "GBP")
        self.assertEqual(invoice["payment_terms"], "14 days")
        self.assertEqual(invoice["tax_amount"], "20.01")
        edited = client.put(f"/invoices/{invoice['id']}", headers=self.test, json={
            "invoice_date":"2026-01-24", "customer_name":"Customer", "branch_name":"Branch",
            "assigned_by":None, "pr_number":None, "subject":None, "payment_terms":"14 days",
            "items":[{"description":"Revised site visit", "qty":1, "uom":"ea", "unit_rate":"100.05"}],
        })
        self.assertEqual(edited.status_code, 200, edited.text)
        self.assertEqual(edited.json()["tax_amount"], "20.01")
        next_quote = self.quote(rate="105")
        self.assertEqual(next_quote["net_amount"], "100.00")
        self.assertEqual(next_quote["tax_amount"], "5.00")
        self.assertEqual(Decimal(next_quote["total_amount"]), Decimal("105.00"))
        old_ies = self.quote(auth=self.ies)
        self.assertEqual(old_ies["reference_number"], "IES/QT/1001")
        self.assertEqual(old_ies["payment_terms"], "As per KFC Policy.")
        self.assertEqual(Decimal(old_ies["total_amount"]), Decimal("100"))
        with patch("app.services.pdf_service._render_pdf_bytes", side_effect=lambda html: html.encode()):
            for path in (f"/quotations/{qid}/pdf", f"/invoices/{invoice['id']}/pdf"):
                html = client.get(path, headers=self.test).text
                for expected in ("Sample Supplier", "Sample Address", "GBP 120.06", "VAT (20%)", "#124370"):
                    self.assertIn(expected, html)
                self.assertIn('src="data:image/png;base64,iVBOR', html)
                self.assertNotIn("New Supplier", html)
                self.assertEqual(client.get(path, headers=self.ies).status_code, 404)
            legacy = client.get(f"/quotations/{old_ies['id']}/pdf", headers=self.ies).text
            self.assertIn("header_logo.png", legacy)
            self.assertIn("stamp.png", legacy)
            self.assertNotIn("Sample Supplier", legacy)
