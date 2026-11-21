import json
from decimal import Decimal
from tempfile import TemporaryDirectory
from unittest import TestCase
from unittest.mock import patch

from sqlalchemy.orm import Session

from app import auth, database
from app.models.company import Company
import test_company_isolation as baseline


class UKVatTests(TestCase):
    def setUp(self):
        self.folder = self.enterContext(TemporaryDirectory())
        self.client = self.enterContext(baseline.CompanyIsolation.enter_contexts(self.folder))
        with Session(database.engine) as db, db.begin():
            db.add(Company(code="UK", name="Sample UK supplier", credentials=json.dumps(auth.new_credentials("sample"))))
        self.uk = self.login("UK", "sample")
        self.ies = self.login("IES", "first")

    def login(self, company, password):
        login = self.client.post("/auth/login", json={"company": company, "password": password})
        self.assertEqual(login.status_code, 200)
        return {"Authorization": "Bearer " + login.json()["token"]}

    def configure(self, mode):
        return self.client.put("/settings/", headers=self.uk, json={
            "company_name": "Sample UK supplier", "address": "1 Supplier Road, London",
            "document_settings": {"currency": "GBP", "locale": "en-GB", "date_format": "dmy",
                                  "time_zone": "Europe/London", "vat_registration_number": "GB123456789",
                                  "tax_mode": mode, "tax_rate": "20"},
        })

    def create_quote(self, headers, items):
        return self.client.post("/quotations/", headers=headers, json={
            "quotation_date": "2026-11-19", "customer_name": "Sample Customer",
            "branch_name": "Sample Work Site", "items": [
                {"description": name, "qty": 1, "uom": "ea", "unit_rate": price, "vat_rate": rate}
                for name, price, rate in items
            ],
        })

    def test_exclusive_and_inclusive_invoice_snapshots(self):
        invoice_ids = []
        for index, (mode, prices, net, vat, gross) in enumerate((
            ("exclusive", ("100", "20", "5"), "125.00", "21.00", "146.00"),
            ("inclusive", ("120", "105", "5"), "205.00", "25.00", "230.00"),
        ), start=1):
            self.assertEqual(self.configure(mode).status_code, 200)
            lines = list(zip(("Service", "Item", "Zero-rated item"), prices, (None, "5", "0")))
            quote_result = self.create_quote(self.uk, lines)
            self.assertEqual(quote_result.status_code, 200, quote_result.text)
            quote = quote_result.json()
            self.assertEqual(quote["time_zone"], "Europe/London")
            quote_id = quote["id"]
            change = self.client.patch(f"/quotations/{quote_id}/status", headers=self.uk, json={"status":"Approved"})
            self.assertEqual(change.status_code, 200)
            base = {"quotation_id": quote_id, "invoice_date": "2026-11-21"}
            self.assertEqual(self.client.post("/invoices/", headers=self.uk, json=base).status_code, 422)
            invoice_result = self.client.post("/invoices/", headers=self.uk, json={
                **base, "tax_point": "2026-11-20", "customer_address": "2 Customer Street, Leeds",
            })
            self.assertEqual(invoice_result.status_code, 200, invoice_result.text)
            invoice = invoice_result.json()
            self.assertEqual(invoice["invoice_number"], f"VAT-{index:06d}")
            for key, expected in (("net_amount", net), ("tax_amount", vat), ("total_amount", gross)):
                self.assertEqual(Decimal(invoice[key]), Decimal(expected))
            self.assertEqual(invoice["tax_point"], "2026-11-20")
            self.assertEqual([Decimal(i["vat_rate"]) for i in invoice["items"][1:]], [Decimal(5), Decimal(0)])
            invoice_ids.append(invoice["id"])
            self.assertEqual(self.client.get(f"/invoices/{invoice['id']}", headers=self.ies).status_code, 404)

        invoice_id = invoice_ids[0]
        path = f"/invoices/{invoice_id}"
        self.assertEqual(self.client.patch(path + "/status", headers=self.uk, json={"status": "Sent"}).status_code, 200)
        self.assertEqual(self.client.patch(path + "/status", headers=self.uk, json={"status": "Draft"}).status_code, 409)
        self.assertEqual(self.client.delete(path, headers=self.uk).status_code, 409)
        with patch("app.services.pdf_service._render_pdf_bytes", side_effect=lambda html: html.encode()):
            pdf = self.client.get(path + "/pdf", headers=self.uk).text
        for phrase in ("VAT Invoice", "GB123456789", "2 Customer Street", "21/11/2026", "20/11/2026",
                       "Unit ex VAT", "20%", "5%", "0%", "GBP 125.00", "GBP 21.00", "GBP 146.00"):
            self.assertIn(phrase, pdf)

    def test_vat_configuration_is_opt_in(self):
        invalid = self.client.put("/settings/", headers=self.uk, json={"document_settings":{"time_zone":"No/SuchZone"}})
        self.assertEqual(invalid.status_code, 422)
        invalid = self.client.put("/settings/", headers=self.uk, json={"document_settings":{
            "currency":"GBP", "vat_registration_number":"GB123456789", "tax_mode":"exclusive",
        }})
        self.assertEqual(invalid.status_code, 422)
        self.assertEqual(self.create_quote(self.ies, [("Visit", "25", "20")]).status_code, 422)
        quote = self.create_quote(self.ies, [("Visit", "25", None)]).json()
        self.assertEqual(quote["reference_number"], "IES/QT/1001")
        self.assertIsNone(quote["vat_registration_number"])
        self.assertEqual(quote["payment_terms"], "As per KFC Policy.")
