"""Isolated production build and Edge smoke test; requires Playwright in the test environment."""
import argparse
from contextlib import ExitStack
import json
import os
from pathlib import Path
import shutil
import socket
import subprocess
import sys
from tempfile import TemporaryDirectory
import time

ROOT = Path(__file__).resolve().parents[2]


def free_port():
    with socket.socket() as listener:
        listener.bind(("127.0.0.1", 0))
        return listener.getsockname()[1]


def serve_api(folder, port):
    from sqlalchemy import create_engine
    import uvicorn
    from app import auth, database, main
    engine = create_engine("sqlite:///" + str(folder / "sample.db"), connect_args={"check_same_thread": False})
    database.engine = main.engine = engine
    database.SessionLocal.configure(bind=engine)
    database.Base.metadata.create_all(engine)
    auth.AUTH_CONFIG_PATH = folder / "auth.json"
    auth.set_password("Disposable browser test password")
    uvicorn.run(main.app, host="127.0.0.1", port=port, log_level="warning", access_log=False)


def run(offline_fonts=None):
    import httpx
    from playwright.sync_api import sync_playwright
    with TemporaryDirectory(prefix=".infinity-check-", dir=ROOT) as scratch, ExitStack() as stack:
        folder = Path(scratch)
        frontend = folder / "frontend"
        shutil.copytree(ROOT / "frontend", frontend, ignore=shutil.ignore_patterns(
            "node_modules", ".next", ".env*", "*.tsbuildinfo",
        ))
        subprocess.run(["cmd", "/c", "mklink", "/J", str(frontend / "node_modules"),
                        str(ROOT / "frontend/node_modules")], check=True, capture_output=True)
        node = shutil.which("node")
        next_cli = ROOT / "frontend/node_modules/next/dist/bin/next"
        build_log = stack.enter_context((folder / "build.log").open("w+", encoding="utf-8"))
        build_env = os.environ.copy()
        if offline_fonts:
            # Next's test hook supplies local font responses without changing application source.
            paths = [(offline_fonts / filename).resolve().as_posix() for filename in (
                "inter-latin.woff2", "space-grotesk-latin.woff2",
            )]
            if sys.platform == "win32":
                paths = [path[2:] for path in paths]
            responses = folder / "font-responses.cjs"
            responses.write_text("""module.exports = new Proxy({}, {get: (_, url) => {
                const inter = url.includes('family=Inter');
                const path = inter ? INTER_PATH : SPACE_PATH;
                const family = inter ? 'Inter' : 'Space Grotesk';
                return `/* latin */\n@font-face { font-family: '${family}'; font-style: normal;
                    font-weight: 100 900; src: url(${path}) format('woff2'); }`;
            }});""".replace("INTER_PATH", json.dumps(paths[0])).replace("SPACE_PATH", json.dumps(paths[1])),
                encoding="utf-8")
            build_env["NEXT_FONT_GOOGLE_MOCKED_RESPONSES"] = str(responses)
        build = subprocess.run([node, str(next_cli), "build", "--webpack"], cwd=frontend,
                               stdout=build_log, stderr=subprocess.STDOUT, timeout=300, env=build_env)
        build_log.seek(0)
        output = build_log.read()
        print(output, flush=True)
        if build.returncode:
            raise RuntimeError("The isolated production build failed.")
        api_port, web_port = free_port(), free_port()
        api = f"http://127.0.0.1:{api_port}"
        web = f"http://127.0.0.1:{web_port}"
        for label, command, cwd in (
            ("api", [sys.executable, str(Path(__file__)), "--serve-api", str(folder), "--port", str(api_port)], ROOT / "backend"),
            ("web", [node, str(next_cli), "start", "-H", "127.0.0.1", "-p", str(web_port)], frontend),
        ):
            log = stack.enter_context((folder / (label + ".log")).open("w", encoding="utf-8"))
            process = subprocess.Popen(command, cwd=cwd, stdout=log, stderr=subprocess.STDOUT,
                                       creationflags=subprocess.CREATE_NO_WINDOW)
            def stop(child=process):
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=15)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait()
            stack.callback(stop)
        client = stack.enter_context(httpx.Client(base_url=api, timeout=15))
        for address in (api + "/health", web + "/login"):
            deadline = time.monotonic() + 90
            while True:
                try:
                    if httpx.get(address, timeout=2).status_code == 200:
                        break
                except httpx.HTTPError:
                    pass
                if time.monotonic() >= deadline:
                    raise RuntimeError("Isolated test server failed to start.")
                time.sleep(0.25)
        token = client.post("/auth/login", json={"password": "Disposable browser test password"}).json()["token"]
        client.headers["Authorization"] = "Bearer " + token
        def post(path, body):
            result = client.post(path, json=body)
            result.raise_for_status()
            return result.json()
        customer = post("/customers/", {"name": "Browser customer"})
        branch = post("/branches/", {"customer_id": customer["id"], "name": "Browser branch"})
        job = post("/jobs/", {"branch_id": branch["id"]})
        quote = post("/quotations/", {"quotation_date": "2026-12-01", "customer_name": customer["name"],
            "branch_name": branch["name"], "customer_id": customer["id"], "branch_id": branch["id"],
            "items": [{"description": "Browser custom service", "qty": 1, "uom": "ea", "unit_rate": 25}]})
        credit = post("/credits/", {"direction": "Receivable", "party_name": "Browser customer", "amount": 5,
                                    "date": "2026-12-01"})
        with ExitStack() as browser_stack:
            playwright = browser_stack.enter_context(sync_playwright())
            browser = playwright.chromium.launch(channel="msedge", headless=True)
            browser_stack.callback(browser.close)
            context = browser.new_context(viewport={"width": 1440, "height": 1000})
            context.add_init_script("localStorage.setItem('infinity_erp_auth_token', " + json.dumps(token) + ")")
            def proxy(route):
                upstream = route.fetch(url=api + route.request.url.split(":8000", 1)[1])
                route.fulfill(response=upstream, headers={**upstream.headers,
                    "access-control-allow-origin": web, "access-control-allow-credentials": "true"})
            context.route("http://127.0.0.1:8000/**", proxy)
            page = context.new_page()
            page_errors = []
            page.on("pageerror", lambda error: page_errors.append(str(error)))
            def change_status(target, comment, visible_history=True):
                page.get_by_label("Change status", exact=True).select_option(target)
                button = page.get_by_role("button", name="Save status", exact=True)
                assert button.is_disabled(), "A blank comment enabled a status change."
                page.get_by_label("Reason for change (required)").fill(comment)
                with page.expect_response(lambda response: response.request.method in ("PATCH", "PUT")
                                          and response.url.startswith("http://127.0.0.1:8000")) as saved:
                    button.click()
                assert saved.value.ok, saved.value.text()
                if visible_history:
                    page.get_by_text(comment, exact=True).wait_for()
            page.goto(web + f"/quotations/{quote['id']}")
            change_status("Approved", "Browser approval reason")
            page.get_by_role("button", name="Generate Invoice", exact=True).click()
            page.wait_for_url("**/invoices/*")
            invoice_id = int(page.url.rsplit("/", 1)[1])
            change_status("Sent", "Browser invoice sent reason")
            page.goto(web + f"/quotations/{quote['id']}/edit")
            page.get_by_role("note").wait_for()
            page.locator("textarea").last.fill("Browser quotation revision")
            page.get_by_role("button", name="Save Changes", exact=True).click()
            page.wait_for_url(web + f"/quotations/{quote['id']}")
            page.goto(web + f"/invoices/{invoice_id}")
            page.get_by_text("Updated because quotation", exact=False).first.wait_for()
            assert "Browser quotation revision" in page.locator("body").inner_text()
            pdf = client.get(f"/invoices/{invoice_id}/pdf", timeout=90)
            assert pdf.status_code == 200 and pdf.content.startswith(b"%PDF"), "Native invoice PDF failed."
            page.goto(web + f"/jobs/{job['id']}")
            change_status("Completed", "Browser job completion reason")
            page.goto(web + "/credits")
            page.locator("summary").filter(has_text="Change status").click()
            change_status("Settled", "Browser settlement reason", visible_history=False)
            # The default Open filter removes a settled row; check its saved history directly.
            result = client.get(f"/history/credits/{credit['id']}").json()
            assert result[0]["comment"] == "Browser settlement reason"
            assert not page_errors, page_errors
            print("Edge passed: required comments, quotation approval, invoice creation, quotation sync notice, job and credit status.")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--serve-api", type=Path)
    parser.add_argument("--port", type=int)
    parser.add_argument("--offline-fonts", type=Path, help="Optional directory of local test font fixtures")
    args = parser.parse_args()
    if args.serve_api:
        sys.path.insert(0, str(ROOT / "backend"))
        serve_api(args.serve_api, args.port)
    else:
        run(args.offline_fonts)
