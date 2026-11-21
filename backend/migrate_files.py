"""Verify database-owned local files and copy them to the configured private bucket."""
import argparse
from hashlib import sha256
from pathlib import Path

from fastapi import HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import engine
from app.models import CompanySettings, Document, Invoice, Quotation
from app.services import private_storage as storage


def references(db):
    assets = set()
    for doc in db.scalars(select(Document)):
        if doc.document_type != "job-photo":
            raise ValueError("A historical attachment needs an explicit type and storage mapping.")
        assets.add(("job-photos", doc.company_id, doc.file_path))
    for model, field in (
        (CompanySettings, CompanySettings.brand_assets),
        (Quotation, Quotation.document_snapshot),
        (Invoice, Invoice.document_snapshot),
    ):
        for company, data in db.execute(select(model.company_id, field)):
            values = data if model is CompanySettings else (data or {}).get("assets")
            for key in (values or {}).values():
                assets.add(("branding", company, key))
    return sorted(assets)


def source_data(root, area, company, key):
    name = storage.object_name(area, company, key)
    if not name:
        raise ValueError("The database contains an invalid private file reference.")
    path = root / name
    if not path.resolve().is_relative_to(root):
        raise ValueError("A file points outside the source storage.")
    with path.open("rb") as stream:
        data = stream.read(storage.MAX_OBJECT_SIZE + 1)
    if not data or len(data) > storage.MAX_OBJECT_SIZE:
        raise ValueError("A source file is empty or exceeds the allowed size.")
    return data


def migrate(root, db, apply):
    root = root.resolve()
    refs = references(db)
    checked = [(ref, sha256(source_data(root, *ref)).digest()) for ref in refs]
    if apply:
        storage.verify_bucket()
        for (area, company, key), checksum in checked:
            data = source_data(root, area, company, key)
            if sha256(data).digest() != checksum:
                raise ValueError("A source file changed during the transfer.")
            remote = storage.read(root / area, area, company, key)
            if remote is None:
                storage.write(root / area, area, company, key, data)
                remote = storage.read(root / area, area, company, key)
            if remote is None or len(remote) != len(data) or sha256(remote).digest() != checksum:
                raise ValueError("An object differs from the verified source file.")
    return len(refs)


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path, help="Existing private storage directory")
    parser.add_argument("--apply", action="store_true", help="Copy verified files into the configured bucket")
    args = parser.parse_args()
    try:
        with Session(engine) as db:
            count = migrate(args.source, db, args.apply)
    except (ValueError, RuntimeError) as exc:
        parser.exit(1, f"{exc}\n")
    except (OSError, HTTPException):
        parser.exit(1, "Private file verification failed. Check the source directory and bucket permissions.\n")
    print(f"Verified {count} referenced files {'in object storage' if args.apply else 'on local disk'}.")
