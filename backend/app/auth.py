import hashlib
import hmac
import json
import re
import secrets
import time
from dataclasses import dataclass

from fastapi import Header, HTTPException, Query
from sqlalchemy import select
from sqlalchemy.orm import Session
from app.config import settings

AUTH_CONFIG_PATH = settings.auth_config
TOKEN_LIFETIME_SECONDS = 30 * 24 * 60 * 60


@dataclass(frozen=True)
class Identity:
    id: int
    code: str
    user_id: int | None = None
    role: str = "legacy"
    full_name: str | None = None
    email: str | None = None
    company_name: str | None = None


def password_hash(password, salt):
    return hashlib.pbkdf2_hmac("sha256", password.encode(), salt.encode(), 200_000).hex()


def new_credentials(password):
    salt = secrets.token_hex(16)
    return dict(salt=salt, password_hash=password_hash(password, salt), secret_key=secrets.token_hex(32))


def set_password(password):
    config = new_credentials(password)
    temporary = AUTH_CONFIG_PATH.with_suffix(".tmp-" + secrets.token_hex(8))
    temporary.write_text(json.dumps(config), encoding="utf-8")
    temporary.replace(AUTH_CONFIG_PATH)


def company_credentials(*, code=None, company_id=None):
    from app.database import engine
    from app.models.company import Company

    lookup = Company.code == code if code is not None else Company.id == company_id
    with Session(engine) as db:
        company = db.scalar(select(Company).where(lookup))
        if company is None:
            return None, None
        if company.id == 1:
            config = json.loads(AUTH_CONFIG_PATH.read_text(encoding="utf-8")) if AUTH_CONFIG_PATH.exists() else None
        else:
            config = json.loads(company.credentials) if company.credentials else None
        return Identity(company.id, company.code), config


def signature(config, payload):
    return hmac.new(config["secret_key"].encode(), payload.encode(), hashlib.sha256).hexdigest()


def login_token(code, password):
    if settings.production:
        raise HTTPException(404, "Use your staff account to sign in.")
    company, config = company_credentials(code=code.strip().upper())
    if not config or not hmac.compare_digest(password_hash(password, config["salt"]), config["password_hash"]):
        raise HTTPException(401, "Incorrect company or password.")
    payload = f"{company.id}.{int(time.time()) + TOKEN_LIFETIME_SECONDS}"
    return f"{payload}.{signature(config, payload)}"


def require_auth(authorization: str | None = Header(default=None), token: str | None = Query(default=None)):
    if authorization and authorization.startswith("Session "):
        from app.accounts import lookup
        from app.database import engine
        with Session(engine) as db:
            account = lookup(db, authorization[8:], "session")
            if account:
                user, company = account
                return Identity(company.id, company.code, user.id, user.role, user.full_name, user.email, company.name)
        raise HTTPException(401, "Session expired or revoked.")
    if settings.production:
        raise HTTPException(401, "Sign in with your staff account.")
    candidate = authorization[7:].strip() if authorization and authorization.startswith("Bearer ") else token
    # Before Phase 2, IES sessions signed only the expiry. Only the IES key accepts that format.
    match = re.fullmatch(r"(?:(\d{1,18})\.)?(\d{1,12})\.([0-9a-f]{64})", candidate or "", flags=re.ASCII)
    if match and int(match[2]) > time.time():
        company, config = company_credentials(company_id=int(match[1] or 1))
        if config and hmac.compare_digest(signature(config, candidate.rsplit(".", 1)[0]), match[3]):
            return company
    raise HTTPException(401, "Session expired or invalid - please log in again.")
