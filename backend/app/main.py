
from fastapi import Depends, FastAPI, HTTPException
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse
from fastapi.middleware.cors import CORSMiddleware

from sqlalchemy import text
from sqlalchemy.exc import SQLAlchemyError

from app import database
from app.config import settings
from app.auth import require_auth

from app.routes.auth import router as auth_router
from app.routes.accounts import router as accounts_router
from app.routes.job_files import router as job_files_router
from app.routes.items import router as items_router
from app.routes.customers import router as customers_router
from app.routes.branches import router as branches_router
from app.routes.jobs import router as jobs_router
from app.routes.quotations import router as quotations_router
from app.routes.invoices import router as invoices_router
from app.routes.settings import router as settings_router
from app.routes.expenses import router as expenses_router
from app.routes.assets import router as assets_router
from app.routes.credits import router as credits_router
from app.routes.balances import router as balances_router


# Import models so SQLAlchemy knows about all tables
from app.models import (
    Customer,
    Branch,
    Item,
    Job,
    Quotation,
    QuotationItem,
    QuotationRevision,
    Invoice,
    InvoiceItem,
    Document,
    Payment,
    CompanySettings,
)
from app.models.expense import Expense
from app.models.asset import Asset
from app.models.credit import Credit


app = FastAPI(
    title="Ovelah ERP",
    version="1.0.0",
    docs_url=None if settings.production else "/docs",
    redoc_url=None if settings.production else "/redoc",
    openapi_url=None if settings.production else "/openapi.json",
)


@app.exception_handler(RequestValidationError)
async def invalid_request(request, error):
    # Pydantic's default error includes rejected input, which can contain passwords and one-time codes.
    issues = [{"loc":e["loc"], "type":e["type"], "msg":"Invalid value."} for e in error.errors()]
    return JSONResponse(status_code=422, content={"detail":issues})


# ---------------------------------------------------------
# CORS
# ---------------------------------------------------------

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
    # Without this, the browser hides Content-Disposition from
    # JS on cross-origin responses (frontend:3000 -> backend:8000
    # counts as cross-origin) - the download helper needs to read
    # it to use the server-generated filename instead of a generic
    # fallback.
    expose_headers=["Content-Disposition"],
)


# ---------------------------------------------------------
# Routers
#
# Every router below requires a valid login (see app/auth.py) -
# applied centrally here via `dependencies=[Depends(require_auth)]`
# rather than touching every individual route function. The auth
# router itself is deliberately NOT protected - that's the login
# endpoint, you need to be able to call it before you have a token.
# ---------------------------------------------------------

app.include_router(auth_router)
app.include_router(accounts_router)
app.include_router(job_files_router)

protected = [Depends(require_auth)]

app.include_router(items_router, dependencies=protected)
app.include_router(customers_router, dependencies=protected)
app.include_router(branches_router, dependencies=protected)
app.include_router(jobs_router, dependencies=protected)
app.include_router(quotations_router, dependencies=protected)
app.include_router(invoices_router, dependencies=protected)
app.include_router(settings_router, dependencies=protected)
app.include_router(expenses_router, dependencies=protected)
app.include_router(assets_router, dependencies=protected)
app.include_router(credits_router, dependencies=protected)
app.include_router(balances_router, dependencies=protected)


# ---------------------------------------------------------
# Basic routes
# ---------------------------------------------------------

@app.get("/")
def root():
    return {
        "message": "Infinity Engineering Solutions ERP API",
        "status": "running",
    }


@app.get("/health")
def health_check():
    try:
        with database.engine.connect() as connection:
            connection.execute(text("SELECT 1"))
    except SQLAlchemyError:
        raise HTTPException(503, "Database unavailable.") from None
    return {
        "status": "healthy",
    }
