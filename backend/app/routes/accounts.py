import os
import logging
import smtplib
import ssl
from email.message import EmailMessage
from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from pydantic import BaseModel, ConfigDict, EmailStr, Field, StringConstraints
from typing_extensions import Annotated
from sqlalchemy import delete, select, update
from sqlalchemy.orm import Session

from app import database
from app.accounts import AccountEvent, AccountToken, Assignment, User, hash_password, issue, lookup, now, password_matches, record, revoke, throttle, token_digest, SESSION_TTL
from app.auth import require_auth
from app.database import get_db
from app.models import Job
from app.models.company import Company
from app.models.company_settings import CompanySettings
from app.permissions import PERMISSIONS
from app.services import brand_assets

router = APIRouter()
Role = Literal["owner","office","technician"]
Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=160)]
Password = Annotated[str, Field(min_length=15, max_length=256)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid")


class AccountKey(Input):
    company: str = Field(min_length=1,max_length=24)
    email: EmailStr


class Login(AccountKey):
    password: str = Field(min_length=1,max_length=256)


class NewUser(Input):
    full_name: Name
    email: EmailStr
    role: Role


class EditUser(Input):
    role: Role | None = None
    active: bool | None = None


class Redeem(Input):
    code: str = Field(min_length=40,max_length=64)
    password: Password


def public(user):
    return {k:getattr(user,k) for k in ("id","company_id","full_name","email","role","active","created_at","updated_at","last_login")}


def find_user(db, key):
    company = db.scalar(select(Company).where(Company.code == key.company.strip().upper()))
    user = None if not company else db.scalar(select(User).where(User.company_id == company.id, User.email == key.email.lower()))
    return company, user


def limit(request, key, action):
    host = request.client.host if request.client else "unknown"
    throttle(f"{action}|ip|{host}", 100)
    throttle(f"{action}|account|{key.company.strip().upper()}|{key.email.lower()}", 10)


@router.post("/auth/staff/login")
def staff_login(body: Login, request: Request, response: Response):
    limit(request, body, "login")
    with Session(database.engine) as db:
        company, user = find_user(db, body)
        ok = password_matches(body.password, user.password_hash if user else None)
        if not user or not user.active or not ok:
            if company:
                record(db, company.id, None, "login.failed", user.id if user else None)
                db.commit()
            raise HTTPException(401, "Incorrect company, email or password.")
        # A reset or deactivation may finish while the password hash is being checked.
        updated = db.execute(update(User).where(
            User.id == user.id, User.company_id == company.id, User.active.is_(True),
            User.password_hash == user.password_hash,
        ).values(last_login=now()))
        if updated.rowcount != 1:
            raise HTTPException(401, "Incorrect company, email or password.")
        db.execute(delete(AccountToken).where(AccountToken.expires <= now()))
        value = issue(db,user,"session",SESSION_TTL)
        record(db,company.id,user.id,"login")
        db.commit()
        response.headers["Cache-Control"] = "no-store"
        return {"session":value,"expires_in":SESSION_TTL}


@router.get("/me")
def me(response: Response, identity=Depends(require_auth)):
    with Session(database.engine) as db:
        settings = db.scalar(select(CompanySettings).where(CompanySettings.company_id == identity.id))
        options = (settings.document_settings or {}) if settings else {}
        name = settings.company_name if settings else identity.company_name or identity.code
        logo_key = (settings.brand_assets or {}).get("logo") if settings else None
    response.headers["Cache-Control"] = "no-store"
    return dict(user_id=identity.user_id, full_name=identity.full_name, email=identity.email, role=identity.role,
                company_id=identity.id,company_code=identity.code,company_name=name,
                active=True,permissions=sorted(PERMISSIONS[identity.role]),
                brand_logo=bool(logo_key), primary_colour=options.get("primary_colour"),
                secondary_colour=options.get("secondary_colour"), currency=options.get("currency"),
                time_zone=options.get("time_zone"))


@router.get("/branding/logo")
def company_logo(identity=Depends(require_auth)):
    with Session(database.engine) as db:
        settings = db.scalar(select(CompanySettings).where(CompanySettings.company_id == identity.id))
        key = (settings.brand_assets or {}).get("logo") if settings else None
    data = brand_assets.read(identity.id, key)
    if data is None:
        raise HTTPException(404, "Company logo is unavailable.")
    return Response(data, media_type="image/png", headers={
        "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
    })


@router.post("/auth/staff/logout",status_code=204)
def logout(request: Request, identity=Depends(require_auth)):
    if identity.user_id:
        with Session(database.engine) as db, db.begin():
            db.execute(delete(AccountToken).where(AccountToken.company_id==identity.id, AccountToken.user_id==identity.user_id,
                       AccountToken.digest==token_digest(request.headers["authorization"][8:])))
            record(db,identity.id,identity.user_id,"logout")


def mail_config():
    host, sender = os.getenv("OVELAH_SMTP_HOST"), os.getenv("OVELAH_MAIL_FROM")
    if not host or not sender or (os.getenv("OVELAH_SMTP_USER") and not os.getenv("OVELAH_SMTP_PASSWORD")):
        raise HTTPException(503,"Email delivery has not been configured.")
    return host, sender


def send_code(to, code, purpose):
    host, sender = mail_config()
    message = EmailMessage()
    message["From"], message["To"] = sender, to
    message["Subject"] = "Ovelah account invitation" if purpose == "invite" else "Ovelah password recovery"
    message.set_content(f"Enter this one-time code on the Ovelah account activation or recovery page within 30 minutes:\n\n{code}")
    try:
        with smtplib.SMTP(host,int(os.getenv("OVELAH_SMTP_PORT","587")),timeout=10) as smtp:
            smtp.starttls(context=ssl.create_default_context())
            if os.getenv("OVELAH_SMTP_USER"):
                smtp.login(os.environ["OVELAH_SMTP_USER"],os.environ["OVELAH_SMTP_PASSWORD"])
            smtp.send_message(message)
    except (OSError, ValueError, smtplib.SMTPException) as exc:
        raise HTTPException(503,"Email delivery is temporarily unavailable.") from exc


def deliver(db, user, purpose):
    active = db.scalar(select(User.active).where(User.id == user.id, User.company_id == user.company_id).with_for_update())
    if not active:
        return
    db.execute(delete(AccountToken).where(AccountToken.user_id==user.id,AccountToken.company_id==user.company_id,
                                         AccountToken.purpose.in_(["invite","reset"])))
    code = issue(db,user,purpose,1800)
    db.flush()
    send_code(user.email,code,purpose)


@router.post("/auth/staff/recover",status_code=202)
def recover(body: AccountKey, request: Request):
    limit(request,body,"recover")
    mail_config()
    with Session(database.engine) as db, db.begin():
        company, user = find_user(db,body)
        if user and user.active:
            try:
                deliver(db,user,"reset")
                record(db,company.id,None,"recovery.request",user.id)
            except HTTPException as exc:
                if exc.status_code != 503:
                    raise
                db.rollback()
                logging.getLogger(__name__).warning("Recovery email delivery failed.")
    return {"message":"If this account is available, a recovery code will be sent."}


@router.post("/auth/staff/redeem",status_code=204)
def redeem(body: Redeem, request: Request):
    throttle("redeem|"+(request.client.host if request.client else "unknown"),30)
    with Session(database.engine) as db, db.begin():
        database.begin_write(db)
        purpose = "reset"
        found = lookup(db, body.code, purpose)
        if not found:
            purpose = "invite"
            found = lookup(db, body.code, purpose)
        if not found:
            raise HTTPException(400,"Invalid or expired code.")
        user, company = found
        db.execute(select(User.id).where(User.id == user.id, User.company_id == company.id).with_for_update())
        if not lookup(db, body.code, purpose):
            raise HTTPException(400,"Invalid or expired code.")
        user.password_hash = hash_password(body.password)
        user.updated_at = now()
        revoke(db,user)
        record(db,company.id,user.id,"password.set",user.id)


@router.get("/users")
def users(db: Session = Depends(get_db)):
    return [public(user) for user in db.scalars(select(User).order_by(User.full_name))]


@router.post("/users",status_code=201)
def invite(body: NewUser, db: Session = Depends(get_db)):
    user = User(full_name=body.full_name,email=body.email.lower(),role=body.role,active=True,
                created_at=now(),updated_at=now())
    db.add(user)
    db.flush()
    deliver(db,user,"invite")
    record(db,user.company_id,db.info["user_id"],"user.invited",user.id)
    db.commit()
    return public(user)


@router.patch("/users/{user_id}")
def edit_user(user_id: int, body: EditUser, db: Session = Depends(get_db)):
    database.begin_write(db, db.info["company_id"])
    actor = db.get(User, db.info["user_id"])
    if not actor or not actor.active or actor.role != "owner":
        raise HTTPException(403, "An active owner is required.")
    user = db.get(User,user_id)
    if not user:
        raise HTTPException(404,"User unavailable.")
    if user.id == db.info["user_id"] and (body.active is False or body.role not in (None,"owner")):
        raise HTTPException(409,"Another owner must manage your access.")
    if body.role is not None:
        user.role=body.role
    if body.active is not None:
        user.active=body.active
    user.updated_at=now()
    revoke(db,user)
    record(db,user.company_id,db.info["user_id"],"user.access_changed",user.id)
    db.commit()
    return public(user)


@router.post("/users/{user_id}/recover",status_code=202)
def owner_recovery(user_id: int, db: Session = Depends(get_db)):
    user=db.get(User,user_id)
    if not user or not user.active:
        raise HTTPException(404,"User unavailable.")
    throttle(f"owner-recovery|{db.info['company_id']}|{user.id}",5)
    deliver(db,user,"reset")
    record(db,user.company_id,db.info["user_id"],"owner.recovery",user.id)
    db.commit()
    return {"message":"A recovery code has been sent."}


@router.get("/activity")
def activity(db: Session = Depends(get_db)):
    rows = db.scalars(select(AccountEvent).order_by(AccountEvent.id.desc()).limit(100))
    return [dict(action=r.action,actor_id=r.actor_id,target_id=r.target_id,occurred=r.occurred) for r in rows]


class JobAssignment(Input):
    user_id: int


@router.get("/assignments/technicians")
def technicians(db: Session = Depends(get_db)):
    query = select(User).where(User.active.is_(True), User.role == "technician")
    if db.info["role"] == "technician":
        query = query.where(User.id == db.info["user_id"])
    return [{"id":u.id, "name":u.full_name} for u in db.scalars(query.order_by(User.full_name))]


@router.get("/assignments/{job_id}")
def job_assignment(job_id: int, db: Session = Depends(get_db)):
    if not db.get(Job,job_id):
        raise HTTPException(404,"Job unavailable.")
    row = db.get(Assignment,job_id)
    return {"user_id":row.user_id if row else None,"completion_notes":row.completion_notes if row else ""}


@router.put("/assignments/{job_id}")
def assign(job_id: int, body: JobAssignment, db: Session = Depends(get_db)):
    user=db.get(User,body.user_id)
    if not db.get(Job,job_id) or not user or not user.active or user.role!="technician":
        raise HTTPException(404,"Job or technician unavailable.")
    row=db.get(Assignment,job_id)
    if row:
        row.user_id=user.id
    else:
        db.add(Assignment(job_id=job_id,user_id=user.id))
    record(db,db.info["company_id"],db.info["user_id"],"job.assigned",job_id)
    db.commit()
    return {"job_id":job_id,"user_id":user.id}


class Progress(Input):
    status: Literal["In Progress","Completed"]
    completion_notes: str = Field(min_length=1,max_length=4000)


@router.put("/jobs/{job_id}/progress")
def progress(job_id: int, body: Progress, db: Session = Depends(get_db)):
    job=db.get(Job,job_id)
    assignment=db.get(Assignment,job_id)
    if not job or not assignment:
        raise HTTPException(404,"Assigned job unavailable.")
    job.status=body.status
    assignment.completion_notes=body.completion_notes
    record(db,db.info["company_id"],db.info["user_id"],"job.progress",job_id)
    db.commit()
    return {"job_id":job_id,"status":job.status,"completion_notes":assignment.completion_notes}
