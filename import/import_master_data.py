from pathlib import Path
import os
import sys
from decimal import Decimal, InvalidOperation

from openpyxl import load_workbook
from sqlalchemy.engine import make_url
from sqlalchemy.orm import Session


# ============================================================
# PATHS
# ============================================================

PROJECT_ROOT = Path(__file__).resolve().parent.parent
BACKEND_DIR = PROJECT_ROOT / "backend"
IMPORT_DIR = Path(__file__).resolve().parent

# IMPORTANT:
# Connect directly to the existing ERP database.
database_url = make_url(os.environ.get("INFINITY_DATABASE_URL") or
                        "sqlite:///" + (BACKEND_DIR / "infinity_erp.db").as_posix())
if database_url.get_backend_name() != "sqlite" or database_url.database in (None, "", ":memory:"):
    raise RuntimeError("This import script requires a local SQLite file.")
DATABASE_FILE = Path(database_url.database)


# Allow Python to import the backend app/models
sys.path.insert(0, str(BACKEND_DIR))


os.environ["DATABASE_URL"] = database_url.render_as_string(hide_password=False)
from app.database import SessionLocal
from app.models import Customer, Branch, Item


# ============================================================
# DATABASE
# ============================================================

def ies_session():
    return SessionLocal(info={"company_id": 1, "company_code": "IES"})


# ============================================================
# EXCEL FILES
# ============================================================

CUSTOMERS_FILE = IMPORT_DIR / "ERP_CUSTOMERS.xlsx"
LOCATIONS_FILE = IMPORT_DIR / "ERP_LOCATIONS.xlsx"
ITEMS_FILE = IMPORT_DIR / "ERP_ITEMS.xlsx"


# ============================================================
# HELPERS
# ============================================================

def normalize_text(value):
    """
    Clean whitespace and convert an Excel value to text.
    """
    if value is None:
        return ""

    return " ".join(str(value).strip().split())


def normalize_name(value):
    """
    Used for comparing names without case differences.
    """
    return normalize_text(value).lower()


def to_decimal(value):
    """
    Convert Excel rate values to Decimal.
    """
    if value is None or value == "":
        return Decimal("0")

    if isinstance(value, Decimal):
        return value

    try:
        return Decimal(
            str(value).replace(",", "").strip()
        )
    except (InvalidOperation, ValueError):
        raise ValueError(
            f"Invalid numeric value: {value}"
        )


def load_sheet(file_path, sheet_name=None):
    """
    Read an Excel file and return rows as dictionaries.
    """

    if not file_path.exists():
        raise FileNotFoundError(
            f"Excel file not found:\n{file_path}"
        )

    workbook = load_workbook(
        file_path,
        data_only=True
    )

    if sheet_name:

        if sheet_name not in workbook.sheetnames:
            raise ValueError(
                f"Sheet '{sheet_name}' not found in "
                f"{file_path.name}.\n"
                f"Available sheets: "
                f"{workbook.sheetnames}"
            )

        worksheet = workbook[sheet_name]

    else:
        worksheet = workbook.active

    rows = list(
        worksheet.iter_rows(
            values_only=True
        )
    )

    if not rows:
        return []

    headers = [
        normalize_text(header)
        for header in rows[0]
    ]

    records = []

    for row in rows[1:]:

        if all(value is None for value in row):
            continue

        record = {}

        for index, header in enumerate(headers):

            if not header:
                continue

            value = (
                row[index]
                if index < len(row)
                else None
            )

            record[header] = value

        records.append(record)

    return records


def get_column(record, *possible_names):
    """
    Find a value using several possible Excel
    column names.
    """

    normalized_record = {
        normalize_text(key).lower(): value
        for key, value in record.items()
    }

    for name in possible_names:

        key = normalize_text(name).lower()

        if key in normalized_record:
            return normalized_record[key]

    return None


# ============================================================
# VALIDATE FILES
# ============================================================

def validate_files():

    print()
    print("Checking import files...")
    print()

    files = [
        CUSTOMERS_FILE,
        LOCATIONS_FILE,
        ITEMS_FILE,
    ]

    for file_path in files:

        if not file_path.exists():

            raise FileNotFoundError(
                f"\nMissing file:\n"
                f"{file_path}\n\n"
                "Make sure the file is inside "
                "the import folder."
            )

        print(
            f"  ✓ {file_path.name}"
        )

    print()
    print("All import files found.")


# ============================================================
# VALIDATE DATABASE
# ============================================================

def validate_database():

    print()
    print("Checking ERP database...")
    print()

    print(
        f"Database: {DATABASE_FILE}"
    )

    if not DATABASE_FILE.exists():

        raise FileNotFoundError(
            "\nThe ERP database was not found:\n"
            f"{DATABASE_FILE}\n\n"
            "Make sure you have already created "
            "the database from the backend."
        )

    # Test the connection
    db = ies_session()

    try:

        customer_count = (
            db.query(Customer).count()
        )

        branch_count = (
            db.query(Branch).count()
        )

        item_count = (
            db.query(Item).count()
        )

        print(
            f"  ✓ Customers table: {customer_count} records"
        )

        print(
            f"  ✓ Branches table: {branch_count} records"
        )

        print(
            f"  ✓ Items table: {item_count} records"
        )

    finally:
        db.close()


# ============================================================
# IMPORT CUSTOMERS
# ============================================================

def import_customers(db):

    print()
    print("========================================")
    print("IMPORTING CUSTOMERS")
    print("========================================")

    records = load_sheet(
        CUSTOMERS_FILE
    )

    added = 0
    existing = 0

    for row_number, record in enumerate(
        records,
        start=2
    ):

        name = get_column(
            record,
            "Customer Name",
            "Name",
            "Customer"
        )

        if not name:

            print(
                f"  ⚠ Row {row_number}: "
                "Customer name is empty. "
                "Skipping."
            )

            continue

        name = normalize_text(name)

        customer = (
            db.query(Customer)
            .filter(
                Customer.name == name
            )
            .first()
        )

        if customer:

            existing += 1

            print(
                f"  ✓ Existing: {name}"
            )

            continue

        customer = Customer(
            name=name
        )

        db.add(customer)

        added += 1

        print(
            f"  + Added: {name}"
        )

    db.flush()

    print()
    print(
        f"Customers added:    {added}"
    )
    print(
        f"Customers existing: {existing}"
    )

    return added, existing


# ============================================================
# FIND KFC CUSTOMER
# ============================================================

def get_kfc_customer(db):

    customers = (
        db.query(Customer)
        .all()
    )

    for customer in customers:

        normalized = normalize_name(
            customer.name
        )

        if normalized in {
            "kentucky fried chicken",
            "kfc",
        }:

            return customer

    return None


# ============================================================
# IMPORT LOCATIONS / BRANCHES
# ============================================================

def import_locations(db):

    print()
    print("========================================")
    print("IMPORTING LOCATIONS")
    print("========================================")

    records = load_sheet(
        LOCATIONS_FILE
    )

    added = 0
    existing = 0

    customer = get_kfc_customer(db)

    if not customer:

        raise RuntimeError(
            "KFC customer was not found "
            "after customer import."
        )

    print(
        f"Customer: {customer.name}"
    )

    for row_number, record in enumerate(
        records,
        start=2
    ):

        location_name = get_column(
            record,
            "Location Name",
            "Location",
            "Branch Name",
            "Branch"
        )

        if not location_name:

            print(
                f"  ⚠ Row {row_number}: "
                "Location name is empty. "
                "Skipping."
            )

            continue

        location_name = normalize_text(
            location_name
        )

        site_id = get_column(
            record,
            "Site ID",
            "Site_Id",
            "site_id"
        )

        if site_id:
            site_id = normalize_text(
                site_id
            )

        branch = (
            db.query(Branch)
            .filter(
                Branch.customer_id
                == customer.id,
                Branch.name
                == location_name,
            )
            .first()
        )

        if branch:

            existing += 1

            print(
                f"  ✓ Existing: "
                f"{location_name}"
            )

            continue

        branch = Branch(
            customer_id=customer.id,
            name=location_name,
            address=None,
            site_id=site_id or None,
        )

        db.add(branch)

        added += 1

        print(
            f"  + Added: "
            f"{location_name}"
        )

    db.flush()

    print()
    print(
        f"Locations added:    {added}"
    )
    print(
        f"Locations existing: {existing}"
    )

    return added, existing


# ============================================================
# IMPORT ITEMS
# ============================================================

def import_items(db):

    print()
    print("========================================")
    print("IMPORTING ITEMS")
    print("========================================")

    records = load_sheet(
        ITEMS_FILE
    )

    added = 0
    existing = 0

    for row_number, record in enumerate(
        records,
        start=2
    ):

        description = get_column(
            record,
            "Description",
            "Clean Description",
            "Item Description"
        )

        uom = get_column(
            record,
            "UOM",
            "Unit",
            "Unit of Measure"
        )

        rate = get_column(
            record,
            "Default Rate",
            "Rate",
            "Unit Rate"
        )

        if not description:

            print(
                f"  ⚠ Row {row_number}: "
                "Description is empty. "
                "Skipping."
            )

            continue

        if not uom:

            print(
                f"  ⚠ Row {row_number}: "
                f"UOM missing for "
                f"'{description}'. "
                "Skipping."
            )

            continue

        description = normalize_text(
            description
        )

        uom = normalize_text(
            uom
        )

        rate = to_decimal(rate)

        existing_item = (
            db.query(Item)
            .filter(
                Item.description
                == description
            )
            .first()
        )

        if existing_item:

            existing += 1

            print(
                f"  ✓ Existing: "
                f"{description}"
            )

            continue

        item = Item(
            description=description,
            uom=uom,
            default_rate=rate,
            is_active=True,
        )

        db.add(item)

        added += 1

        print(
            f"  + Added: "
            f"{description} "
            f"| UOM: {uom} "
            f"| Rate: {rate}"
        )

    db.flush()

    print()
    print(
        f"Items added:    {added}"
    )
    print(
        f"Items existing: {existing}"
    )

    return added, existing


# ============================================================
# MAIN
# ============================================================

def main():

    print()
    print("==============================================")
    print(" INFINITY ENGINEERING SOLUTIONS ERP")
    print(" MASTER DATA IMPORT")
    print("==============================================")
    print()

    db = None

    try:

        # ------------------------------------------
        # 1. CHECK EXCEL FILES
        # ------------------------------------------

        validate_files()

        # ------------------------------------------
        # 2. CHECK DATABASE
        # ------------------------------------------

        validate_database()

        # ------------------------------------------
        # 3. OPEN DATABASE SESSION
        # ------------------------------------------

        db = ies_session()

        # ------------------------------------------
        # 4. IMPORT CUSTOMERS
        # ------------------------------------------

        customer_added, customer_existing = (
            import_customers(db)
        )

        # ------------------------------------------
        # 5. IMPORT LOCATIONS
        # ------------------------------------------

        location_added, location_existing = (
            import_locations(db)
        )

        # ------------------------------------------
        # 6. IMPORT ITEMS
        # ------------------------------------------

        item_added, item_existing = (
            import_items(db)
        )

        # ------------------------------------------
        # 7. COMMIT
        # ------------------------------------------

        db.commit()

        # ------------------------------------------
        # 8. SUCCESS
        # ------------------------------------------

        print()
        print("==============================================")
        print(" IMPORT COMPLETED SUCCESSFULLY")
        print("==============================================")

        print()
        print("Customers:")
        print(
            f"  Added:    {customer_added}"
        )
        print(
            f"  Existing: {customer_existing}"
        )

        print()
        print("Locations:")
        print(
            f"  Added:    {location_added}"
        )
        print(
            f"  Existing: {location_existing}"
        )

        print()
        print("Items:")
        print(
            f"  Added:    {item_added}"
        )
        print(
            f"  Existing: {item_existing}"
        )

        print()
        print(
            "Database changes have been committed."
        )

        print()

    except Exception as error:

        if db:
            db.rollback()

        print()
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        print(" IMPORT FAILED")
        print("!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!")
        print()
        print(
            "No database changes were committed."
        )
        print()
        print("ERROR:")
        print(error)
        print()

        sys.exit(1)

    finally:

        if db:
            db.close()


# ============================================================
# RUN
# ============================================================

if __name__ == "__main__":
    main()
