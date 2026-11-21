"""Run from backend with python -m unittest discover -s tests."""
import json
import os
from contextlib import contextmanager, ExitStack
from pathlib import Path
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from unittest.mock import patch
from uuid import uuid4

from alembic import command
from alembic.config import Config
from fastapi.testclient import TestClient
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session

from app import auth, database
from app.main import app
from app.models.company import Company


class CompanyIsolation(unittest.TestCase):
    def test_two_companies(self):
        with tempfile.TemporaryDirectory() as directory, self.enter_contexts(directory) as client:
            with Session(database.engine) as db, db.begin():
                db.add(Company(code="ACME", name="Acme", credentials=json.dumps(auth.new_credentials("second"))))
            def login(**body):
                r = client.post("/auth/login", json=body)
                self.assertEqual(r.status_code, 200)
                return {"Authorization": "Bearer " + r.json()["token"]}
            ies = login(password="first")
            acme = login(company="ACME", password="second")
            self.assertEqual(client.post("/auth/login", json={"company":"ACME","password":"first"}).status_code, 401)
            config = json.loads(auth.AUTH_CONFIG_PATH.read_text())
            expiry = str(int(time.time()) + 60)
            legacy = expiry + "." + auth.signature(config, expiry)
            self.assertEqual(client.get("/customers/", params={"token":legacy}).status_code, 200)
            def post(path, data, headers):
                r = client.post(path, headers=headers, json=data)
                self.assertEqual(r.status_code, 200, r.text)
                return r.json()
            quote = dict(quotation_date="2026-01-01", customer_name="Customer", branch_name="Branch",
                         items=[dict(description="Visit", qty=1, uom="ea", unit_rate=25)])
            for headers, code in [(ies,"IES"), (acme,"ACME")]:
                self.assertEqual(client.get("/customers/", headers=headers).json(), [])
                customer = post("/customers/", {"name":code}, headers)
                if code == "ACME":
                    self.assertEqual(client.patch(f"/invoices/{ies_invoice}/status", headers=headers, json={"status":"Paid"}).status_code,404)
                    self.assertEqual(client.get("/balances/customers", headers=headers).json(),[])
                    self.assertEqual(client.get(f"/customers/{ies_customer}", headers=headers).status_code,404)
                    self.assertEqual(client.put(f"/customers/{ies_customer}", headers=headers, json={"name":"test"}).status_code,404)
                    self.assertEqual(client.delete(f"/customers/{ies_customer}", headers=headers).status_code,404)
                    self.assertEqual(client.post("/branches/", json={"name":"B","customer_id":ies_customer}, headers=headers).status_code,409)
                    self.assertEqual(client.post("/quotations/", json=dict(quote, customer_id=ies_customer), headers=headers).status_code,409)
                    for path in [f"/quotations/{ies_quote}", f"/quotations/{ies_quote}/pdf",
                                 f"/quotations/{ies_quote}/revisions", f"/invoices/{ies_invoice}/receiving-pdf",
                                 f"/invoices/{ies_invoice}/pdf"]:
                        self.assertEqual(client.get(path,headers=headers).status_code,404)
                item = post("/items/", dict(description="Visit",uom="ea",default_rate=25),headers)
                lines = [dict(quote["items"][0],item_id=item["id"])]
                document = post("/quotations/", dict(quote, customer_id=customer["id"], items=lines), headers)
                self.assertEqual(document["reference_number"], code+"/QT/1001")
                qid = document["id"]
                self.assertEqual(client.delete(f"/items/{item['id']}", headers=headers).status_code,200)
                saved = client.get(f"/quotations/{qid}",headers=headers).json()["items"][0]
                self.assertIsNone(saved["item_id"])
                self.assertEqual(saved["description"], "Visit")
                self.assertEqual(client.patch(f"/quotations/{qid}/status",headers=headers,json={"status":"Approved"}).status_code,200)
                inv = post("/invoices/", {"invoice_date":"2026-01-02","quotation_id":qid},headers)
                self.assertEqual(inv["invoice_number"],"1001")
                with patch("app.services.pdf_service._render_pdf_bytes", side_effect=lambda html: html.encode()):
                    for path in (f"/quotations/{qid}/pdf", f"/invoices/{inv['id']}/pdf",
                                 f"/invoices/{inv['id']}/receiving-pdf"):
                        response = client.get(path, headers=headers)
                        self.assertEqual(response.status_code, 200)
                        self.assertEqual("header_logo.png" in response.text, code == "IES")
                        if code == "ACME":
                            self.assertIn("ACME", response.text)
                            self.assertNotIn("signature.png", response.text)
                self.assertEqual([r["id"] for r in client.get("/invoices/",headers=headers).json()],[inv["id"]])
                self.assertEqual(len(client.get("/balances/customers",headers=headers).json()),1)
                if code=="IES":
                    ies_customer, ies_quote, ies_invoice = customer["id"], qid, inv["id"]
            self.assertEqual(len(client.get("/customers/",params={"token":legacy}).json()),1)
            with ThreadPoolExecutor(max_workers=4) as pool:
                numbers = list(pool.map(lambda _: post("/quotations/", quote, acme)["reference_number"], range(8)))
            self.assertEqual(set(numbers), {f"ACME/QT/{n}" for n in range(1002,1010)})
            self.assertEqual(post("/quotations/",quote,ies)["reference_number"],"IES/QT/1002")

    @staticmethod
    @contextmanager
    def enter_contexts(directory):
        with ExitStack() as stack:
            yield CompanyIsolation.make_client(stack, directory)

    @staticmethod
    def make_client(stack, directory):
        url = "sqlite:///" + (Path(directory)/"test.db").as_posix()
        if postgres_url := os.environ.get("OVELAH_TEST_POSTGRES_URL"):
            postgres_url = make_url(postgres_url)
            if postgres_url.drivername != "postgresql+psycopg" or not (postgres_url.database or "").endswith("_qa"):
                raise RuntimeError("The PostgreSQL test database must use psycopg and have a name ending in _qa.")
            admin = database.make_engine(postgres_url)
            stack.callback(admin.dispose)
            schema = "test_" + uuid4().hex
            with admin.begin() as connection:
                connection.exec_driver_sql(f"CREATE SCHEMA {schema}")

            def drop_schema():
                with admin.begin() as connection:
                    connection.exec_driver_sql(f"DROP SCHEMA {schema} CASCADE")

            stack.callback(drop_schema)
            url = postgres_url.update_query_dict({"options": f"-csearch_path={schema}"})
        stack.enter_context(patch.object(database,"DATABASE_URL",url))
        command.upgrade(Config("alembic.ini"),"head")
        engine = database.make_engine(url)
        stack.callback(engine.dispose)
        stack.enter_context(patch.object(database,"engine",engine))
        stack.enter_context(patch.object(database,"SessionLocal",database.sessionmaker(
            bind=engine, class_=database.CompanySession, autoflush=False)))
        stack.enter_context(patch.object(auth,"AUTH_CONFIG_PATH",Path(directory)/"auth.json"))
        auth.set_password("first")
        return stack.enter_context(TestClient(app))
