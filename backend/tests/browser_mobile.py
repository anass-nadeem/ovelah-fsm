"""Mobile and desktop layout checks used by browser_staff.py --mobile."""
from io import BytesIO
import re

from PIL import Image
from playwright.sync_api import expect

CLIENT = "Mobile Service Customer"
BRANCH = "Plant room and external ventilation intake"


def assert_fits(page, width):
    viewport, document = page.evaluate(
        "[document.documentElement.clientWidth, document.documentElement.scrollWidth]"
    )
    assert viewport == width, (page.url, width, viewport)
    assert document <= viewport, (page.url, width, document)


def upload_sample_photo(page):
    photo = BytesIO()
    Image.new("RGB", (12, 12), "gray").save(photo, format="PNG")
    page.get_by_label("Add job photo").set_input_files({
        "name": "sample.png", "mimeType": "image/png", "buffer": photo.getvalue(),
    })
    expect(page.get_by_text("Photo uploaded.")).to_be_visible()
    download = page.get_by_role("link", name="Download photo").get_attribute("href")
    assert page.request.get(download).headers["content-type"] == "image/jpeg"


def touch_workflow(page, base):
    nav_button = page.get_by_role("button", name="Open navigation")
    nav_button.tap()
    drawer = page.get_by_role("dialog", name="Navigation")
    expect(drawer).to_be_visible()
    assert page.evaluate("document.querySelector('dialog').contains(document.activeElement)")
    page.keyboard.press("Escape")
    expect(drawer).to_be_hidden()
    expect(nav_button).to_be_focused()
    nav_button.tap()
    drawer.get_by_role("link", name="Clients", exact=True).tap()
    expect(page).to_have_url(base + "/clients")
    expect(drawer).to_be_hidden()

    page.get_by_role("button", name="Add Client").tap()
    page.get_by_label("Client Name", exact=True).fill(CLIENT)
    assert_fits(page, 360)
    page.get_by_role("button", name="Save Client").tap()
    expect(page.get_by_role("table", name="Clients").get_by_text(CLIENT)).to_be_visible()
    search = page.get_by_placeholder("Search clients...")
    search.fill("unmatched")
    expect(page.get_by_text(CLIENT)).to_have_count(0)
    search.fill("Mobile Service")
    expect(page.get_by_role("table", name="Clients").get_by_text(CLIENT)).to_be_visible()

    page.goto(base + "/branches")
    page.get_by_role("button", name="Add Branch").tap()
    page.get_by_label("Customer", exact=True).select_option(label=CLIENT)
    page.get_by_label("Branch Name").fill(BRANCH)
    page.get_by_label("Address (optional)").fill("A" * 96)
    assert_fits(page, 360)
    page.get_by_role("button", name="Save Branch").tap()
    expect(page.get_by_role("table", name="Branches").get_by_text(BRANCH)).to_be_visible()

    page.goto(base + "/jobs/new")
    page.get_by_label("Customer", exact=True).select_option(label=CLIENT)
    page.get_by_label("Branch", exact=True).select_option(label=BRANCH)
    page.get_by_label("Complaint Description").fill("Check the fan assembly.")
    assert_fits(page, 360)
    page.get_by_role("button", name="Create Job").tap()
    expect(page).to_have_url(re.compile(r"/jobs/\d+$"))
    job_url = page.url
    upload_sample_photo(page)

    item = page.request.post(base + "/api/staff/items/", headers={"Origin": base}, data={
        "description": "Ventilation inspection", "uom": "EA", "default_rate": 25,
    })
    assert item.ok, item.text()
    page.get_by_role("link", name="Create Quotation").tap()
    page.get_by_label("Subject", exact=True).fill("Mobile ventilation service")
    page.get_by_role("button", name="Add Row").tap()
    description = page.get_by_label("Description for line 1")
    description.fill("Ventilation")
    page.get_by_role("button", name=re.compile("Ventilation inspection")).tap()
    expect(description).to_have_value("Ventilation inspection")
    page.get_by_label("Quantity for line 1").fill("2")
    assert_fits(page, 360)
    page.get_by_role("button", name="Save Quotation").tap()
    expect(page).to_have_url(re.compile(r"/quotations/\d+$"))
    quotation_url = page.url
    page.get_by_role("button", name="Mark as Submitted").tap()
    page.get_by_role("button", name="Approve", exact=True).tap()
    expect(page.get_by_role("button", name="Generate Invoice")).to_be_visible()
    page.goto(base + "/invoices")
    page.get_by_role("link", name="Create Invoice").tap()
    expect(page).to_have_url(base + "/quotations?status=Approved")
    page.goto(quotation_url)
    page.get_by_role("button", name="Generate Invoice").tap()
    expect(page).to_have_url(re.compile(r"/invoices/\d+$"))
    invoice_url = page.url
    expect(page.get_by_role("heading", name="Invoice Items", exact=True)).to_be_visible()
    assert_fits(page, 360)

    page.goto(base + "/expenses")
    page.get_by_role("button", name="Add Expense").tap()
    page.get_by_label(re.compile(r"^Amount")).fill("58.50")
    page.get_by_label("Description (optional)").fill("Mobile repair supplies")
    assert_fits(page, 360)
    page.get_by_role("button", name="Save Expense").tap()
    expect(page.get_by_role("table", name="Expenses").get_by_text("Mobile repair supplies")).to_be_visible()

    page.goto(base + "/assets")
    page.get_by_role("button", name="Add Asset").tap()
    page.get_by_label("Asset Name").fill("Portable airflow meter")
    page.get_by_role("button", name="Save Asset").tap()
    expect(page.get_by_role("table", name="Assets").get_by_text("Portable airflow meter")).to_be_visible()
    return job_url, quotation_url, invoice_url


def exercise_mobile(browser, base, password):
    tables = (
        ("/clients", "Clients"), ("/branches", "Branches"), ("/jobs", "Jobs"),
        ("/quotations", "Quotations"), ("/invoices", "Invoices"),
        ("/expenses", "Expenses"), ("/assets", "Assets"), ("/items", "Items"),
    )
    for width in (360, 390, 430, 768, 1024, 1440):
        is_phone = width < 768
        context = browser.new_context(base_url=base, viewport={"width": width, "height": 850},
                                      is_mobile=is_phone, has_touch=width < 1280, service_workers="block")
        try:
            context.route("**/*", lambda route: route.continue_() if route.request.url.startswith(base + "/") else route.abort())
            page = context.new_page()
            page.goto(base + "/account")
            page.get_by_label("Work email").fill("owner@example.com")
            page.get_by_label("Password", exact=True).fill(password)
            page.get_by_role("button", name="Sign in", exact=True).click()
            expect(page).to_have_url(base + "/")
            if width == 360:
                details = touch_workflow(page, base)

            for route, name in tables:
                page.goto(base + route)
                table = page.get_by_role("table", name=name, exact=True)
                expect(table).to_be_visible()
                row = table.locator("tbody tr").first
                expect(row).to_have_css("display", "block" if width < 1280 else "table-row")
                assert_fits(page, width)

            for address in (*details, base + "/settings", base + "/users"):
                page.goto(address)
                expect(page.get_by_role("heading", level=1)).to_be_visible()
                assert_fits(page, width)
            print(f"Passed navigation and layout checks at {width}px.", flush=True)
        finally:
            context.close()
