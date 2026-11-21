"""Private, normalized job photos stored outside the web root."""
import io
from pathlib import Path
import re
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import FileResponse
from PIL import Image, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.accounts import record
from app.database import get_db
from app.models import Document, Job

router = APIRouter(prefix="/attachments")
PHOTO_ROOT = Path(__file__).resolve().parents[3] / "storage" / "job-photos"
MAX_BYTES = 8 * 1024 * 1024


def save_photo(db, job_id, payload, media):
    try:
        with Image.open(io.BytesIO(payload), formats=["JPEG","PNG"]) as image:
            if Image.MIME[image.format] != media or image.width * image.height > 16_000_000:
                raise ValueError()
            image.load()
            clean = image.convert("RGB")
            clean.thumbnail((4096,4096))
            clean.info.clear()
    except (OSError, ValueError, Image.DecompressionBombError, UnidentifiedImageError):
        raise HTTPException(422,"Use a valid JPEG or PNG photo up to 16 megapixels.")
    directory = PHOTO_ROOT / str(db.info["company_id"])
    directory.mkdir(exist_ok=True,parents=True)
    key = secrets.token_hex(24)+".jpg"
    path = directory / key
    with path.open("xb") as stream:
        try:
            clean.save(stream,format="JPEG",quality=88)
        except Exception:
            stream.close()
            path.unlink(missing_ok=True)
            raise
    try:
        photo = Document(job_id=job_id,document_type="job-photo",file_name="job-photo.jpg",file_path=key)
        db.add(photo)
        db.flush()
        record(db,db.info["company_id"],db.info["user_id"],"photo.upload",photo.id)
        db.commit()
    except Exception:
        path.unlink(missing_ok=True)
        raise
    return {"id":photo.id}


@router.post("/{job_id}",status_code=201)
async def upload_photo(job_id: int, request: Request, db: Session=Depends(get_db)):
    if not db.get(Job,job_id):
        raise HTTPException(404,"Job unavailable.")
    media=request.headers.get("content-type")
    if media not in ("image/jpeg","image/png"):
        raise HTTPException(415,"Choose a JPEG or PNG photo.")
    payload=bytearray()
    async for chunk in request.stream():
        if len(payload)+len(chunk)>MAX_BYTES:
            raise HTTPException(413,"Photo exceeds 8 MiB.")
        payload.extend(chunk)
    return await run_in_threadpool(save_photo,db,job_id,payload,media)


@router.get("/{job_id}")
def list_photos(job_id:int, db: Session=Depends(get_db)):
    if not db.get(Job,job_id):
        raise HTTPException(404,"Job unavailable.")
    rows=db.scalars(select(Document).where(Document.job_id==job_id,Document.document_type=="job-photo").order_by(Document.id))
    return [{"id":r.id,"name":r.file_name} for r in rows]


@router.get("/{job_id}/{photo_id}")
def download_photo(job_id:int, photo_id:int, db: Session=Depends(get_db)):
    if not db.get(Job,job_id):
        raise HTTPException(404,"Job unavailable.")
    photo=db.get(Document,photo_id)
    if not photo or photo.job_id!=job_id or photo.document_type!="job-photo" or not re.fullmatch(r"[0-9a-f]{48}\.jpg",photo.file_path):
        raise HTTPException(404,"Photo unavailable.")
    path=PHOTO_ROOT / str(db.info["company_id"]) / photo.file_path
    if not path.is_file():
        raise HTTPException(404,"Photo unavailable.")
    record(db,db.info["company_id"],db.info["user_id"],"photo.download",photo.id)
    db.commit()
    return FileResponse(path,media_type="image/jpeg",filename="job-photo.jpg",headers={"Cache-Control":"no-store","X-Content-Type-Options":"nosniff"})
