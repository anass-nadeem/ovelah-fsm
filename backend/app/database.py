import os

from fastapi import Depends, HTTPException, Request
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
        if state.session.info.get("role") == "technician":
            from sqlalchemy import select
            from app.accounts import Assignment
            from app.models import Branch, Customer, Job
            technician = state.session.info["user_id"]
            jobs = select(Assignment.job_id).where(Assignment.user_id == technician, Assignment.company_id == owner)
            branches = select(Job.__table__.c.branch_id).where(Job.__table__.c.id.in_(jobs), Job.__table__.c.company_id == owner)
            customers = select(Branch.__table__.c.customer_id).where(Branch.__table__.c.id.in_(branches), Branch.__table__.c.company_id == owner)
            state.statement = state.statement.options(
                with_loader_criteria(Job, Job.id.in_(jobs), include_aliases=True),
                with_loader_criteria(Branch, Branch.id.in_(branches), include_aliases=True),
                with_loader_criteria(Customer, Customer.id.in_(customers), include_aliases=True),
                with_loader_criteria(Assignment, Assignment.user_id == technician, include_aliases=True),
            )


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


@event.listens_for(CompanySession, "after_flush")
def audit_business_changes(session, _context):
    from app.accounts import record
    for action, rows in (("create", session.new), ("edit", session.dirty), ("delete", session.deleted)):
        for row in rows:
            table = getattr(row, "__tablename__", "")
            financial = table in {"quotations","invoices","expenses","credits","assets","company_settings"}
            if table == "account_events" or not isinstance(row, CompanyOwned) or not (financial or action == "delete"):
                continue
            if action == "edit" and not session.is_modified(row):
                continue
            record(session, row.company_id, session.info.get("user_id"), table+"."+action, getattr(row,"id",None))


def get_db(request: Request, company=Depends(require_auth)):
    from app.permissions import check
    route = request.scope["route"].path
    module = route.split("/")[1]
    action = "read" if request.method in ("GET","HEAD") else "delete" if request.method == "DELETE" else "write"
    if route == "/jobs/{job_id}/progress":
        action = "progress"
    check(company.role, f"{module}.{action}")
    with SessionLocal(info={"company_id": company.id, "company_code": company.code,
                            "company_name": company.company_name or company.code,
                            "user_id": company.user_id, "role": company.role}) as db:
        try:
            yield db
        except IntegrityError as exc:
            db.rollback()
            raise HTTPException(409, "Record conflicts with existing data or an unavailable linked record.") from exc
