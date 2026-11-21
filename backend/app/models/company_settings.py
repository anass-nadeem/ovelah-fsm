from sqlalchemy import JSON, String, false
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base, CompanyOwned


class CompanySettings(CompanyOwned, Base):
    __tablename__ = "company_settings"

    document_settings: Mapped[dict | None] = mapped_column(JSON)
    brand_assets: Mapped[dict | None] = mapped_column(JSON)
    custom_branding: Mapped[bool] = mapped_column(default=False, server_default=false())

    id: Mapped[int] = mapped_column(primary_key=True)

    company_name: Mapped[str] = mapped_column(
        String(200),
        nullable=False,
    )

    ntn_number: Mapped[str | None] = mapped_column(
        String(50),
        nullable=True,
    )

    address: Mapped[str | None] = mapped_column(
        String(500),
        nullable=True,
    )

    phone: Mapped[str | None] = mapped_column(
        String(100),
        nullable=True,
    )

    email: Mapped[str | None] = mapped_column(
        String(150),
        nullable=True,
    )

    letterhead_path: Mapped[str | None] = mapped_column(
        String(1000),
        nullable=True,
    )
