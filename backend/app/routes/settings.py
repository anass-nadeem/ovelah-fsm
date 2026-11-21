from typing import Literal

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import Response
from sqlalchemy import select
from sqlalchemy.orm import Session
from starlette.concurrency import run_in_threadpool

from app.database import begin_write, get_db
from app.models.company_settings import CompanySettings
from app.models.asset import Asset
from app.models.credit import Credit
from app.models.expense import Expense
from app.models.item import Item
from app.models.invoice import Invoice
from app.models.quotation import Quotation
from app.schemas.settings import (
    CompanySettingsResponse,
    CompanySettingsUpdate,
    DocumentSettings,
)
from app.permissions import check
from app.services import brand_assets
from app.services.document_settings import CONTACT_FIELDS, company_settings


router = APIRouter(
    prefix="/settings",
    tags=["Settings"],
)


def get_or_create_settings(db: Session) -> CompanySettings:
    settings = company_settings(db)

    if settings is None and db.info["company_id"] == 1:
        settings = CompanySettings(
            company_name="Infinity Engineering Solutions",
            ntn_number="I299711-2",
            address=(
                "2nd floor CA 217, opposite bank Al Habib, "
                "Saidpur Road, Rawalpindi"
            ),
            phone="0344-1830738 / 0307-1771304",
            email="official.infinityengsolutions@gmail.com",
        )

    elif settings is None:
        settings = CompanySettings(company_name=db.info["company_name"])
    else:
        return settings

    db.add(settings)
    db.flush()
    return settings


def settings_response(settings):
    data = {field: getattr(settings, field) for field in CONTACT_FIELDS}
    return CompanySettingsResponse(
        **data, id=settings.id, document_settings=settings.document_settings,
        brand_assets=sorted(settings.brand_assets or {}),
    )


@router.get(
    "/",
    response_model=CompanySettingsResponse,
)
def get_settings(
    db: Session = Depends(get_db),
):
    settings = company_settings(db)
    if settings is None:
        begin_write(db, db.info["company_id"])
        settings = get_or_create_settings(db)
        db.commit()
    return settings_response(settings)


@router.put(
    "/",
    response_model=CompanySettingsResponse,
)
def update_settings(
    settings_data: CompanySettingsUpdate,
    db: Session = Depends(get_db),
):
    begin_write(db, db.info["company_id"])
    settings = get_or_create_settings(db)
    update_data = settings_data.model_dump(mode="json", exclude_unset=True)
    if "document_settings" in update_data:
        submitted = update_data.pop("document_settings") or {}
        updated = DocumentSettings.model_validate({**(settings.document_settings or {}), **submitted})
        # Balances and reports aggregate amounts in the workspace's one ledger currency.
        legacy_currency = "PKR" if db.info["company_id"] == 1 else None
        existing = (settings.document_settings or {}).get("currency") or legacy_currency
        if updated.tax_mode != "none" and not (updated.currency or legacy_currency):
            raise HTTPException(422, "Set a document currency before enabling tax.")
        if updated.vat_registration_number and (updated.currency != "GBP" or updated.tax_mode == "none"):
            raise HTTPException(422, "UK VAT invoices require GBP and inclusive or exclusive tax.")
        if (updated.currency or legacy_currency) != existing and any(
            db.scalar(select(model.id).limit(1)) is not None
            for model in (Quotation, Invoice, Credit, Expense, Asset, Item)
        ):
            raise HTTPException(409, "Currency is fixed once the company has priced or financial records.")
        settings.document_settings = updated.model_dump(mode="json", exclude_none=True)

    if (settings.document_settings or {}).get("vat_registration_number") and not update_data.get("address", settings.address):
        raise HTTPException(422, "Set the supplier's registered address for UK VAT invoices.")

    if any(getattr(settings, field) != value for field, value in update_data.items()):
        settings.custom_branding = True
    for field, value in update_data.items():
        setattr(settings, field, value)

    db.commit()
    return settings_response(settings)


AssetKind = Literal["logo", "letterhead", "stamp", "signature"]


@router.get("/branding/{kind}")
def view_asset(kind: AssetKind, db: Session = Depends(get_db)):
    if kind in {"stamp", "signature"}:
        check(db.info["role"], "settings.write")
    settings = company_settings(db)
    key = (settings.brand_assets or {}).get(kind) if settings else None
    data = brand_assets.read(db.info["company_id"], key)
    if data is None:
        raise HTTPException(404, "Branding image is unavailable.")
    return Response(data, media_type="image/png", headers={
        "Cache-Control": "private, no-store", "X-Content-Type-Options": "nosniff",
    })


def replace_asset(db, kind, image):
    begin_write(db, db.info["company_id"])
    settings = get_or_create_settings(db)
    key = brand_assets.save(db.info["company_id"], image)
    settings.brand_assets = {**(settings.brand_assets or {}), kind: key}
    db.commit()
    return settings_response(settings)


@router.put("/branding/{kind}", response_model=CompanySettingsResponse)
async def upload_asset(kind: AssetKind, request: Request, db: Session = Depends(get_db)):
    if request.headers.get("content-type") not in {"image/png", "image/jpeg"}:
        raise HTTPException(415, "Use a PNG or JPEG image.")
    payload = bytearray()
    async for chunk in request.stream():
        if len(payload) + len(chunk) > 4 * 1024 * 1024:
            raise HTTPException(413, "Branding images must be at most 4 MiB.")
        payload.extend(chunk)
    return await run_in_threadpool(replace_asset, db, kind, bytes(payload))


@router.delete("/branding/{kind}", response_model=CompanySettingsResponse)
def remove_asset(kind: AssetKind, db: Session = Depends(get_db)):
    begin_write(db, db.info["company_id"])
    settings = get_or_create_settings(db)
    settings.brand_assets = {name: key for name, key in (settings.brand_assets or {}).items() if name != kind}
    # Historical documents may still reference the previous image.
    db.commit()
    return settings_response(settings)
