"""Run after the frontend build with Playwright and Edge installed. Uses a disposable SQLite database."""
from contextlib import ExitStack, closing, contextmanager
from io import BytesIO
import os
from pathlib import Path
import secrets
import shutil
import socket
import subprocess
import sys
import tempfile
import time
from urllib.request import urlopen
from urllib.error import URLError

BACKEND = Path(__file__).resolve().parents[1]
FRONTEND = BACKEND.parent / "frontend"
sys.path.insert(0, str(BACKEND))


def free_port():
    with closing(socket.socket()) as sock:
        sock.bind(("127.0.0.1",0))
        return sock.getsockname()[1]


def stop(process):
    process.terminate()
    try:
        process.wait(timeout=8)
    except subprocess.TimeoutExpired:
        process.kill()
        process.wait()


def ready(url, process):
    for _ in range(100):
        if process.poll() is not None:
            raise RuntimeError(f"Test process exited {process.returncode}")
        try:
            with urlopen(url,timeout=1) as r:
                if r.status == 200:
                    return
        except (OSError,URLError):
            time.sleep(0.2)
    raise RuntimeError("Test service did not become ready")


@contextmanager
def temporary_workspace():
    scratch = tempfile.TemporaryDirectory()
    try:
        yield scratch.name
    finally:
        for attempt in range(5):
            try:
                scratch.cleanup()
                break
            except PermissionError:
                if attempt == 4:
                    raise
                # Windows can release the terminated API's SQLite handle late.
                time.sleep(0.5)


def exercise(interactive=False, mobile=False):
    from PIL import Image
    from playwright.sync_api import expect, sync_playwright
    from sqlalchemy.orm import Session
    with temporary_workspace() as scratch, ExitStack() as stack:
        api_port, web_port = free_port(), free_port()
        os.environ["OVELAH_ENV"] = "development"
        os.environ["DATABASE_URL"] = "sqlite:///" + (Path(scratch)/"browser.db").as_posix()
        os.environ["OVELAH_AUTH_CONFIG_PATH"] = str(Path(scratch) / "unused-auth.json")
        from create_database import create_database
        create_database()
        from app import accounts, database
        stack.callback(database.engine.dispose)
        password = secrets.token_urlsafe(24)
        accounts.first_owner("IES","Sample Owner","owner@example.com",password)
        with Session(database.engine) as db, db.begin():
            for role,email in (("technician","tech@example.com"),("office","office@example.com")):
                db.add(accounts.User(company_id=1,full_name="Sample "+role.title(),email=email,
                       role=role,active=True,password_hash=accounts.hash_password(password),
                       created_at=accounts.now(),updated_at=accounts.now()))
        base = f"http://localhost:{web_port}"
        api_env = {k:v for k,v in os.environ.items() if not k.startswith(("OVELAH_SMTP_", "OVELAH_MAIL_"))}
        local_renderer = BACKEND.parents[1] / "backend" / "bin" / "weasyprint.exe"
        if local_renderer.is_file():
            api_env.setdefault("WEASYPRINT_EXE_PATH",str(local_renderer))
        api = subprocess.Popen([sys.executable,"-c",
            "from pathlib import Path; import sys, uvicorn; from app.routes import job_files; "
            "from app.services import brand_assets; "
            "job_files.PHOTO_ROOT = Path(sys.argv[2]); "
            "brand_assets.ROOT = Path(sys.argv[3]); "
            "uvicorn.run('app.main:app', host='127.0.0.1', port=int(sys.argv[1]), access_log=False)",
            str(api_port),str(Path(scratch)/"photos"),str(Path(scratch)/"branding")],cwd=BACKEND,env=api_env)
        stack.callback(stop,api)
        ready(f"http://127.0.0.1:{api_port}/health",api)
        env = dict(os.environ, OVELAH_INTERNAL_API_URL=f"http://127.0.0.1:{api_port}", NEXT_TELEMETRY_DISABLED="1")
        env.pop("OVELAH_APP_ORIGIN", None)
        node = subprocess.Popen([shutil.which("node"),"node_modules/next/dist/bin/next","start","-H","127.0.0.1","-p",str(web_port)],cwd=FRONTEND,env=env)
        stack.callback(stop,node)
        ready(base+"/login",node)
        playwright=stack.enter_context(sync_playwright())
        browser=playwright.chromium.launch(channel="msedge",headless=not interactive)
        stack.callback(browser.close)
        if mobile:
            from browser_mobile import exercise_mobile
            exercise_mobile(browser, base, password)
            return
        if interactive:
            context=browser.new_context()
            context.route("**/*",lambda route: route.continue_() if route.request.url.startswith(base+"/") else route.abort())
            page=context.new_page()
            page.goto(base+"/account")
            print("Disposable sample workspace. Use the Edge window opened by this launcher.")
            print("Company code: IES. Accounts: owner@example.com, office@example.com and tech@example.com.")
            print("Temporary sample password:", password)
            print("Close this Edge tab when finished to discard the demo data.")
            if not page.is_closed():
                page.wait_for_event("close", timeout=0)
            return
        for email, path in [("owner@example.com","/"),("office@example.com","/"),("tech@example.com","/jobs")]:
            base = f"http://127.0.0.1:{web_port}" if email.startswith("owner") else f"http://localhost:{web_port}"
            context=browser.new_context()
            stack.callback(context.close)
            # A test context may contact only the isolated frontend.
            context.route("**/*",lambda route: route.continue_() if route.request.url.startswith(base+"/") else route.abort())
            page=context.new_page()
            page.goto(base+"/login")
            page.get_by_role("link",name="Sign in with a staff account").click()
            page.get_by_role("button",name="Sign in",exact=True).click()
            assert page.locator("input:invalid").count() >= 1
            page.get_by_label("Work email").fill(email)
            if email.startswith("owner"):
                page.get_by_label("Password",exact=True).fill("invalid-sample")
                page.get_by_role("button",name="Sign in",exact=True).click()
                expect(page.get_by_role("status")).to_contain_text("Incorrect")
            page.get_by_label("Password",exact=True).fill(password)
            page.get_by_role("button",name="Sign in",exact=True).click()
            expect(page).to_have_url(base+path,timeout=15000)
            me=page.request.get(base+"/api/staff/me")
            assert me.status == 200 and me.json()["email"]==email
            assert any(c["name"]=="ovelah_staff" and c["httpOnly"] for c in context.cookies())
            assert page.evaluate("localStorage.getItem('infinity_erp_auth_token')") is None
            if email.startswith("owner"):
                page.get_by_role("link",name="Staff accounts").click()
                expect(page.get_by_text("tech@example.com",exact=True)).to_be_visible()
                headers = {"Origin":base}

                def create(path, body):
                    result = page.request.post(base+"/api/staff/"+path, headers=headers, data=body)
                    assert result.status == 200, result.text()
                    return result.json()["id"]

                customer = create("customers", {"name":"Example client"})
                branch = create("branches", {"name":"Example building","customer_id":customer})
                job = create("jobs", {"branch_id":branch, "complaint_description":"Sample ventilation visit"})
                quote = create("quotations", {"job_id":job, "quotation_date":"2026-11-21",
                    "customer_name":"Example client", "customer_id":customer, "branch_name":"Example building",
                    "branch_id":branch, "items":[{"description":"Maintenance","qty":1,"uom":"ea","unit_rate":25}]})
                result = page.request.patch(f"{base}/api/staff/quotations/{quote}/status",
                    headers=headers, data={"status":"Approved"})
                assert result.status == 200, result.text()
                invoice = create("invoices", {"invoice_date":"2026-11-21","quotation_id":quote})
                pdf = page.request.get(f"{base}/api/staff/invoices/{invoice}/pdf", timeout=60000)
                assert pdf.status == 200 and pdf.body().startswith(b"%PDF-"), pdf.status
                page.goto(f"{base}/jobs/{job}")
                page.get_by_label("Assigned technician").select_option(label="Sample Technician")
                expect(page.get_by_label("Work notes")).to_be_visible()
                expect(page.get_by_role("status")).to_have_text("Saved.")
                page.get_by_role("link", name="Settings", exact=True).click()
                page.get_by_label("Company name").fill("Sample Services")
                page.get_by_label("Currency code").fill("PKR")
                page.get_by_label("Tax treatment").select_option("exclusive")
                page.get_by_label("Tax rate (%)").fill("20")
                page.get_by_label("Quotation prefix").fill("SAMPLE")
                page.get_by_role("button", name="Save settings").click()
                expect(page.get_by_role("status")).to_have_text("Settings saved.")
                logo = BytesIO()
                Image.new("RGBA", (12, 12), "navy").save(logo, format="PNG")
                page.get_by_label("Company logo").set_input_files(
                    {"name":"logo.png", "mimeType":"image/png", "buffer":logo.getvalue()})
                expect(page.get_by_role("status")).to_have_text("Company logo saved.")
                expect(page.get_by_text("Sample Services", exact=True).filter(visible=True)).to_be_visible()
                assert page.request.get(base+"/api/staff/branding/logo").headers["content-type"] == "image/png"
                branded_quote = create("quotations", {"quotation_date":"2026-11-21", "customer_name":"Example client",
                    "branch_name":"Example building", "items":[{"description":"New visit","qty":1,"uom":"ea","unit_rate":25}]})
                page.goto(f"{base}/quotations/{branded_quote}")
                expect(page.get_by_text("PKR 30.00", exact=True)).to_be_visible()
                branded_pdf = page.request.get(f"{base}/api/staff/quotations/{branded_quote}/pdf", timeout=60000)
                assert branded_pdf.ok and branded_pdf.body().startswith(b"%PDF-")
            else:
                expect(page.get_by_role("link",name="Staff accounts")).to_have_count(0)
                assert page.request.get(base+"/api/staff/users").status==403
                if path == "/":
                    page.get_by_role("link", name="Settings", exact=True).click()
                    expect(page.get_by_label("Company name")).to_be_disabled()
            if path == "/jobs":
                page.goto(f"{base}/jobs/{job}")
                page.get_by_label("Progress").select_option("Completed")
                page.get_by_label("Work notes").fill("Ventilation inspected.")
                page.get_by_role("button",name="Save progress").click()
                expect(page.get_by_role("status")).to_have_text("Saved.")
                assert page.request.get(f"{base}/api/staff/jobs/{job}").json()["status"] == "Completed"
                photo = BytesIO()
                Image.new("RGB",(4,4)).save(photo,format="PNG")
                page.get_by_label("Add job photo").set_input_files(
                    {"name":"example.png","mimeType":"image/png","buffer":photo.getvalue()})
                expect(page.get_by_text("Photo uploaded.")).to_be_visible()
                photo_link = page.get_by_role("link",name="Download photo").get_attribute("href")
                response = page.request.get(base+photo_link)
                assert response.ok and response.headers["content-type"] == "image/jpeg"
                saved = page.request.get(f"{base}/api/staff/assignments/{job}").json()
                assert saved["completion_notes"] == "Ventilation inspected."
            assert page.request.post(base+"/api/staff/auth/staff/logout",headers={"Origin":"http://other.invalid"}).status==403
            page.get_by_role("button",name="Log Out").click()
            expect(page).to_have_url(base+"/login")
            assert page.request.get(base+"/api/staff/me").status==401
        print("Browser checks passed for all three roles, validation, login errors, /me, navigation, CSRF and logout.")
        print("Verified job assignment, completion notes, authorized photo access and Windows invoice PDF rendering.")
        print("Verified branding settings, logo upload, tax display and branded quotation PDF in Edge.")


if __name__ == "__main__":
    import argparse
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--interactive",action="store_true",help="Open Edge to explore disposable sample accounts")
    modes.add_argument("--mobile",action="store_true",help="Run browser checks across phone, tablet and desktop widths")
    options = parser.parse_args()
    exercise(options.interactive, options.mobile)
