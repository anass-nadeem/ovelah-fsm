import os

from fastapi import Depends, HTTPException
from sqlalchemy import ForeignKey, create_engine, event
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker, with_loader_criteria

from app.auth import require_auth

DATABASE_URL = os.environ.get("INFINITY_DATABASE_URL", "sqlite:///./infinity_erp.db")
engine = create_engine(DATABASE_URL, connect_args={"check_same_thread": False, "timeout": 30})


@event.listens_for(engine, "connect")
def enable_foreign_keys(connection, _record):
    connection.execute("PRAGMA foreign_keys=ON")


class Base(DeclarativeBase):
    pass


class CompanyOwned:
    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), index=True)


class CompanySession(Session):
    """Each request has its own identity map and one authenticated owner."""


@event.listens_for(CompanySession, "do_orm_execute")
def scope_queries(state):
    if state.is_select or state.is_update or state.is_delete:
        owner = state.session.info["company_id"]
        state.statement = state.statement.options(with_loader_criteria(
            CompanyOwned, lambda row: row.company_id == owner, include_aliases=True,
        ))


@event.listens_for(CompanySession, "before_flush")
def assign_owner(session, _context, _instances):
    owner = session.info["company_id"]
    for row in session.new:
        if isinstance(row, CompanyOwned):
            row.company_id = owner
    for row in session.dirty | session.deleted:
        if isinstance(row, CompanyOwned) and row.company_id != owner:
            raise ValueError("Cannot change record ownership")


SessionLocal = sessionmaker(bind=engine, class_=CompanySession, autoflush=False)


def get_db(company=Depends(require_auth)):
    with SessionLocal(info={"company_id": company.id, "company_code": company.code}) as db:
        try:
            yield db
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "Record conflicts with existing data or an unavailable linked record.") from exc
