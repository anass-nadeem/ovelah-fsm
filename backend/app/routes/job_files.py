"""Private, normalized job photos stored outside the web root."""
import io
import secrets

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from PIL import Image, UnidentifiedImageError
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.accounts import record
from app.config import settings
from app.database import get_db
from app.models import Document, Job
from app.services import private_storage

router = APIRouter(prefix="/attachments")
PHOTO_ROOT = settings.storage_dir / "job-photos"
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
    key = secrets.token_hex(24)+".jpg"
    buffer = io.BytesIO()
    clean.save(buffer, format="JPEG", quality=88)
    private_storage.write(PHOTO_ROOT, "job-photos", db.info["company_id"], key, buffer.getvalue())
    # A lost connection during COMMIT can leave a durable row. Keep its image.
    photo = Document(job_id=job_id,document_type="job-photo",file_name="job-photo.jpg",file_path=key)
    db.add(photo)
    db.flush()
    record(db,db.info["company_id"],db.info["user_id"],"photo.upload",photo.id)
    db.commit()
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
    if not photo or photo.job_id!=job_id or photo.document_type!="job-photo":
        raise HTTPException(404,"Photo unavailable.")
    data = private_storage.read(PHOTO_ROOT, "job-photos", db.info["company_id"], photo.file_path)
    if data is None:
        raise HTTPException(404,"Photo unavailable.")
    record(db,db.info["company_id"],db.info["user_id"],"photo.download",photo.id)
    db.commit()
    return Response(data, media_type="image/jpeg", headers={
        "Content-Disposition": 'attachment; filename="job-photo.jpg"',
        "Cache-Control": "no-store", "X-Content-Type-Options": "nosniff",
    })
