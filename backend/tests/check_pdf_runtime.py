"""Render historical IES documents to memory using the current platform's PDF runtime."""
from contextlib import closing
import os
from pathlib import Path
import sqlite3
import sys
from tempfile import TemporaryDirectory

BACKEND = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(BACKEND))


def verify(source):
    with TemporaryDirectory() as scratch:
        target = Path(scratch) / "pdf-smoke.db"
        with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as records:
            with closing(sqlite3.connect(target)) as copy:
                records.backup(copy)
        os.environ["OVELAH_ENV"] = "development"
        os.environ["DATABASE_URL"] = "sqlite:///" + target.as_posix()
        from create_database import create_database
        from sqlalchemy import select
        from app.database import SessionLocal, engine
        from app.models import Invoice, Quotation
        from app.services.pdf_service import generate_invoice_pdf, generate_quotation_pdf

        try:
            create_database()
            with SessionLocal(info={"company_id": 1}) as db:
                for model, render in ((Quotation, generate_quotation_pdf), (Invoice, generate_invoice_pdf)):
                    row = db.scalar(select(model).order_by(model.id.desc()).limit(1))
                    if row is None:
                        raise RuntimeError(f"No historical {model.__name__} in the SQLite sample.")
                    result = render(row).getvalue()
                    assert result.startswith(b"%PDF-") and len(result) > 1024, model.__name__
        finally:
            engine.dispose()
    print("Historical IES quotation and invoice rendered successfully from a read-only source copy.")


if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source", type=Path)
    verify(parser.parse_args().source)
