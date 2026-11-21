"""Compare historical Windows PDFs against Phase 3 using disposable SQLite copies."""
import argparse
from contextlib import closing
import hashlib
from io import BytesIO
import json
import os
from pathlib import Path
import re
import sqlite3
import subprocess
import sys
from tempfile import TemporaryDirectory

BACKEND = Path(__file__).resolve().parents[1]


def signatures(data):
    from pypdf import PdfReader

    result = []
    for page in PdfReader(BytesIO(data)).pages:
        drawing = page.get_contents().get_data()
        images = []
        for image in page.images:
            digest = hashlib.sha256(image.data).hexdigest()
            images.append(digest)
            # WeasyPrint assigns private image resource names using the source URI.
            # Compare the image invoked by each draw command across checkouts.
            resource = image.name.rsplit(".", 1)[0].encode()
            drawing = re.sub(rb"/" + re.escape(resource) + rb"(?=\s+Do)", b"/" + digest.encode(), drawing)
        result.append({
            "page_size": [float(value) for value in page.mediabox],
            "text": hashlib.sha256(page.extract_text().encode()).hexdigest(),
            "drawing": hashlib.sha256(drawing).hexdigest(),
            "images": sorted(images),
        })
    return result


def capture(checkout, output):
    sys.path.insert(0, str(checkout))
    from app.database import SessionLocal, engine
    from app.models import Invoice, Quotation
    from app.services.pdf_service import generate_invoice_pdf, generate_quotation_pdf, generate_receiving_pdf
    from sqlalchemy import select

    results = {}
    try:
        with SessionLocal(info={"company_id": 1, "company_code": "IES"}) as db:
            for model, renderers in (
                (Quotation, [generate_quotation_pdf]),
                (Invoice, [generate_invoice_pdf, generate_receiving_pdf]),
            ):
                first = db.scalar(select(model).order_by(model.id).limit(1))
                last = db.scalar(select(model).order_by(model.id.desc()).limit(1))
                if first is None or last is None:
                    raise RuntimeError(f"No sample rows for {model.__name__}")
                for document in dict.fromkeys((first, last)):
                    for render in renderers:
                        results[f"{render.__name__}:{document.id}"] = signatures(render(document).getvalue())
    finally:
        engine.dispose()
    output.write_text(json.dumps(results), encoding="utf-8")


def compare(source, baseline, renderer):
    with TemporaryDirectory() as scratch:
        directory = Path(scratch)
        results = []
        with closing(sqlite3.connect(source.resolve().as_uri() + "?mode=ro", uri=True)) as original:
            for index, checkout in enumerate((baseline, BACKEND)):
                target = directory / f"stage{index}.db"
                with closing(sqlite3.connect(target)) as restored:
                    original.backup(restored)
                target_url = "sqlite:///" + target.as_posix()
                env = dict(os.environ, OVELAH_ENV="development", DATABASE_URL=target_url,
                           INFINITY_DATABASE_URL=target_url,
                           WEASYPRINT_EXE_PATH=str(renderer))
                subprocess.run([sys.executable, "create_database.py"], cwd=checkout, env=env, check=True)
                report = directory / f"pdf{index}.json"
                subprocess.run([sys.executable, str(Path(__file__).resolve()), "--capture", str(checkout),
                                str(report)], cwd=checkout, env=env, check=True)
                results.append(json.loads(report.read_text(encoding="utf-8")))

        before, after = results
        if before != after:
            differences = {key: [field for field in ("page_size", "text", "drawing", "images")
                            if [page[field] for page in before.get(key, [])] !=
                               [page[field] for page in after.get(key, [])]]
                           for key in before.keys() | after.keys() if before.get(key) != after.get(key)}
            raise RuntimeError(f"Historical PDF differences: {differences}")
        print(f"{len(before)} historical PDFs matched page size, text, drawing instructions and images.")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--capture"]:
        capture(*(Path(arg).resolve() for arg in sys.argv[2:]))
    else:
        parser = argparse.ArgumentParser(description=__doc__)
        parser.add_argument("source", type=Path)
        parser.add_argument("baseline_backend", type=Path)
        parser.add_argument("windows_renderer", type=Path)
        args = parser.parse_args()
        compare(args.source, args.baseline_backend.resolve(), args.windows_renderer.resolve())
