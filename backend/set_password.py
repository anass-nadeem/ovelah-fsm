"""
Run this once (from the backend/ folder) to set the app's shared
login password. Safe to run again later to change it - it always
overwrites whatever password was set before.

Usage:
    python set_password.py
"""

import argparse
import getpass
import json
import re

from sqlalchemy import select
from sqlalchemy.orm import Session
from app.database import engine
from app.models.company import Company
from app.models.company_settings import CompanySettings
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from app.auth import new_credentials, set_password


def main():
    parser = argparse.ArgumentParser(description="Set a company's shared password")
    parser.add_argument("--company", default="IES", help="Company login code (defaults to IES)")
    parser.add_argument("--name", help="Display name when creating a new company")
    args = parser.parse_args()
    code = args.company.strip().upper()
    if not re.fullmatch(r"[A-Z][A-Z0-9-]{0,23}", code):
        parser.error("Use a short company code of letters, digits or hyphens.")
    print(f"Set the password for {code}.")

    password = getpass.getpass("New password: ")

    if len(password) < 4:
        print("Password must be at least 4 characters. Nothing was changed.")
        return

    confirm = getpass.getpass("Confirm password: ")

    if password != confirm:
        print("Passwords didn't match. Nothing was changed.")
        return

    if code == "IES":
        set_password(password)
    else:
        with Session(engine) as db, db.begin():
            company = db.scalar(select(Company).where(Company.code == code))
            if company is None:
                if not args.name:
                    parser.error("--name is required when creating a company")
                company = Company(code=code, name=args.name)
                db.add(company)
                db.flush()
                db.add(CompanySettings(company_id=company.id, company_name=args.name))
            company.credentials = json.dumps(new_credentials(password))

    print()
    print("Password set. Restart uvicorn if it's currently running.")


if __name__ == "__main__":
    main()