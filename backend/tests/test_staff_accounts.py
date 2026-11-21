import io
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch

from PIL import Image
from sqlalchemy import select
from sqlalchemy.orm import Session

from app import accounts, database
from app.models.company import Company
from app.routes import job_files
import test_company_isolation as baseline


class StaffAccounts(unittest.TestCase):
    def setUp(self):
        self.folder = self.enterContext(TemporaryDirectory())
        self.client = self.enterContext(baseline.CompanyIsolation.enter_contexts(self.folder))
        self.enterContext(patch.object(job_files,"PHOTO_ROOT",Path(self.folder)/"files"))
        self.delivery = self.enterContext(patch("app.routes.accounts.send_code"))
        self.secret = "Correct sample password 137!"
        accounts.first_owner("IES","Example Owner","owner@example.com",self.secret)
        with Session(database.engine) as db, db.begin():
            db.add(Company(code="ACME",name="Example Engineering"))
        accounts.first_owner("ACME","Second Owner","owner@example.com",self.secret)
        self.owner = self.login("owner@example.com")
        self.other = self.login("owner@example.com","ACME")

    def login(self,email,code="IES"):
        r=self.client.post("/auth/staff/login",json={"company":code,"email":email,"password":self.secret})
        self.assertEqual(r.status_code,200,r.text)
        return {"Authorization":"Session "+r.json()["session"]}

    def invite(self,role):
        email=role+"@example.com"
        r=self.client.post("/users",headers=self.owner,json={"full_name":"Sample "+role,"email":email,"role":role})
        self.assertEqual(r.status_code,201,r.text)
        code=self.delivery.call_args.args[1]
        body={"code":code,"password":self.secret}
        self.assertEqual(self.client.post("/auth/staff/redeem",json=body).status_code,204)
        self.assertEqual(self.client.post("/auth/staff/redeem",json=body).status_code,400)
        return r.json()["id"],self.login(email)

    def test_account_lifecycle(self):
        c=self.client
        uid,office=self.invite("office")
        me=c.get("/me",headers=office).json()
        self.assertEqual((me["user_id"],me["role"],me["company_code"]),(uid,"office","IES"))
        self.assertNotIn("password_hash",c.get("/users",headers=self.owner).text)
        self.assertEqual(c.get("/users",headers=office).status_code,403)
        self.assertEqual(c.get("/credits/",headers=office).status_code,403)
        self.assertEqual(c.get("/invoices/",headers=office).status_code,200)
        self.assertEqual(c.patch(f"/users/{uid}",headers=self.other,json={"active":False}).status_code,404)
        self.assertEqual(c.patch(f"/users/{uid}",headers=self.owner,json={"company_id":2}).status_code,422)
        self.assertEqual(c.post("/customers/",headers=self.owner,json={"name":"Example","company_id":2}).status_code,422)
        self.assertEqual(c.post("/auth/staff/logout",headers=office).status_code,204)
        self.assertEqual(c.get("/me",headers=office).status_code,401)
        office=self.login("office@example.com")
        self.assertEqual(c.patch(f"/users/{uid}",headers=self.owner,json={"active":False}).status_code,200)
        self.assertEqual(c.get("/me",headers=office).status_code,401)
        self.assertEqual(c.patch(f"/users/{uid}",headers=self.owner,json={"active":True}).status_code,200)
        self.assertEqual(c.get("/me",headers=office).status_code,401)
        new=self.login("office@example.com")
        self.assertEqual(c.post(f"/users/{uid}/recover",headers=self.owner).status_code,202)
        code=self.delivery.call_args.args[1]
        self.assertEqual(c.post("/auth/staff/redeem",json={"code":code,"password":self.secret+"2"}).status_code,204)
        self.assertEqual(c.get("/me",headers=new).status_code,401)
        self.assertEqual(c.get("/me",headers=self.owner).status_code,200)
        self.assertEqual(len(c.get("/users",headers=self.other).json()),1)
        self.assertTrue(c.get("/activity",headers=self.owner).json())
        legacy=c.post("/auth/login",json={"password":"first"}).json()["token"]
        self.assertEqual(c.get("/users",headers={"Authorization":"Bearer "+legacy}).status_code,403)

    def test_assigned_job_and_photo(self):
        c=self.client
        uid,tech=self.invite("technician")
        def post(path,body):
            r=c.post(path,headers=self.owner,json=body)
            self.assertEqual(r.status_code,200,r.text)
            return r.json()["id"]
        jobs=[]
        for label in ("Assigned","Other"):
            cid=post("/customers/",{"name":label})
            branch=post("/branches/",{"customer_id":cid,"name":label})
            jobs.append(post("/jobs/",{"branch_id":branch}))
        job=jobs[0]
        r=c.put(f"/assignments/{job}",headers=self.owner,json={"user_id":uid})
        self.assertEqual(r.status_code,200,r.text)
        self.assertEqual([j["id"] for j in c.get("/jobs/",headers=tech).json()],[job])
        for module in ("branches","customers"):
            self.assertEqual([o["name"] for o in c.get(f"/{module}/",headers=tech).json()],["Assigned"])
        self.assertEqual(c.delete(f"/jobs/{job}",headers=self.other).status_code,404)
        self.assertEqual(c.get(f"/jobs/{jobs[1]}",headers=tech).status_code,404)
        self.assertEqual(c.get("/balances/customers",headers=tech).status_code,403)
        self.assertEqual(c.put(f"/jobs/{job}",headers=tech,json={"status":"Completed"}).status_code,403)
        self.assertEqual(c.put(f"/jobs/{job}/progress",headers=tech,json={"status":"Completed","completion_notes":"Done","role":"owner"}).status_code,422)
        r=c.put(f"/jobs/{job}/progress",headers=tech,json={"status":"Completed","completion_notes":"Checked"})
        self.assertEqual(r.status_code,200,r.text)
        out=io.BytesIO()
        Image.new("RGB",(4,4)).save(out,format="PNG")
        hdr={**tech,"Content-Type":"image/png"}
        self.assertEqual(c.post(f"/attachments/{job}",headers=hdr,content=b"invalid image").status_code,422)
        r=c.post(f"/attachments/{job}",headers=hdr,content=out.getvalue())
        self.assertEqual(r.status_code,201,r.text)
        url=f"/attachments/{job}/{r.json()['id']}"
        self.assertEqual(c.get(url,headers=tech).headers["content-type"],"image/jpeg")
        self.assertEqual(c.get(url,headers=self.other).status_code,404)
        self.assertEqual(c.get(f"/attachments/{jobs[1]}",headers=tech).status_code,404)

    def test_expiry_and_throttle(self):
        with Session(database.engine) as db, db.begin():
            session=db.get(accounts.AccountToken,accounts.token_digest(self.owner["Authorization"][8:]))
            session.expires=accounts.now()-1
        self.assertEqual(self.client.get("/me",headers=self.owner).status_code,401)
        for _ in range(10):
            response=self.client.post("/auth/staff/login",json={"company":"IES","email":"unknown@example.com","password":"invalid"})
            self.assertEqual(response.status_code,401)
        response=self.client.post("/auth/staff/login",json={"company":"IES","email":"unknown@example.com","password":"invalid"})
        self.assertEqual(response.status_code,429)
