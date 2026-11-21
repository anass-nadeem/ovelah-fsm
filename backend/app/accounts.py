"""Named accounts and revocable opaque tokens. Authentication resolves its tenant before business queries."""
import hashlib
import hmac
import secrets
import time

from fastapi import HTTPException
from sqlalchemy import ForeignKey, String, delete, select, text
from sqlalchemy.orm import Mapped, Session, mapped_column

from app import database
from app.database import Base, CompanyOwned
from app.models.company import Company

SESSION_TTL = 8 * 3600
ITERATIONS = 600_000


class User(CompanyOwned, Base):
    __tablename__ = "users"
    id: Mapped[int] = mapped_column(primary_key=True)
    full_name: Mapped[str]
    email: Mapped[str]
    password_hash: Mapped[str | None]
    role: Mapped[str]
    active: Mapped[bool]
    created_at: Mapped[int]
    updated_at: Mapped[int]
    last_login: Mapped[int | None]


class AccountToken(CompanyOwned, Base):
    __tablename__ = "account_tokens"
    digest: Mapped[str] = mapped_column(String, primary_key=True)
    user_id: Mapped[int]
    purpose: Mapped[str]
    expires: Mapped[int]


class Assignment(CompanyOwned, Base):
    __tablename__ = "job_assignments"
    job_id: Mapped[int] = mapped_column(ForeignKey("jobs.id"), primary_key=True)
    user_id: Mapped[int]
    completion_notes: Mapped[str | None]


class AccountEvent(CompanyOwned, Base):
    __tablename__ = "account_events"
    id: Mapped[int] = mapped_column(primary_key=True)
    actor_id: Mapped[int | None]
    action: Mapped[str]
    target_id: Mapped[int | None]
    occurred: Mapped[int]


def now():
    return int(time.time())


def record(db, owner, actor, action, target=None):
    db.add(AccountEvent(company_id=owner, actor_id=actor, action=action, target_id=target, occurred=now()))


def hash_password(value, salt=None):
    salt = salt or secrets.token_hex(16)
    digest = hashlib.pbkdf2_hmac("sha256", value.encode(), bytes.fromhex(salt), ITERATIONS)
    return f"pbkdf2-sha256${ITERATIONS}${salt}${digest.hex()}"


def password_matches(value, encoded):
    if not encoded:
        hash_password(value)
        return False
    algorithm, rounds, salt, digest = encoded.split("$")
    if algorithm != "pbkdf2-sha256":
        return False
    actual = hashlib.pbkdf2_hmac("sha256", value.encode(), bytes.fromhex(salt), int(rounds))
    return hmac.compare_digest(actual.hex(), digest)


def token_digest(value):
    return hashlib.sha256(value.encode()).hexdigest()


def issue(db, user, purpose, ttl):
    value = secrets.token_urlsafe(32)
    db.add(AccountToken(digest=token_digest(value), user_id=user.id, company_id=user.company_id,
                        purpose=purpose, expires=now()+ttl))
    return value


def lookup(db, value, purpose):
    return db.execute(select(User, Company).join(Company, Company.id == User.company_id)
        .join(AccountToken, (AccountToken.user_id == User.id) & (AccountToken.company_id == User.company_id))
        .where(AccountToken.digest == token_digest(value), AccountToken.purpose == purpose,
               AccountToken.expires > now(), User.active.is_(True))).first()


def revoke(db, user):
    db.execute(delete(AccountToken).where(AccountToken.company_id == user.company_id, AccountToken.user_id == user.id))


def throttle(bucket, limit, window=900):
    """Atomic fixed-window counter shared by workers. Commit even when a subsequent login fails."""
    stamp = now()
    key = token_digest(bucket)
    with database.engine.begin() as connection:
        connection.execute(text("DELETE FROM auth_limits WHERE starts <= :cutoff"), {"cutoff":stamp-window})
        count = connection.execute(text("""INSERT INTO auth_limits(scope,starts,attempts) VALUES (:key,:stamp,1)
            ON CONFLICT(scope) DO UPDATE SET attempts=auth_limits.attempts+1 RETURNING attempts"""),
            {"key":key,"stamp":stamp}).scalar_one()
    if count > limit:
        raise HTTPException(429, "Please try again later.", headers={"Retry-After": str(window)})


def first_owner(code, name, email, password):
    with Session(database.engine) as db, db.begin():
        database.begin_write(db)
        company = db.scalar(select(Company).where(Company.code == code).with_for_update())
        if not company or db.scalar(select(User.id).where(User.company_id == company.id, User.role == "owner")):
            raise ValueError("Company unavailable or an owner already exists.")
        owner = User(company_id=company.id, full_name=name, email=email.lower(), password_hash=hash_password(password),
                     role="owner", active=True, created_at=now(), updated_at=now())
        db.add(owner)
        db.flush()
        record(db, company.id, owner.id, "owner.bootstrap", owner.id)
