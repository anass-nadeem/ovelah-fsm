from sqlalchemy import ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class Company(Base):
    __tablename__ = "companies"

    id: Mapped[int] = mapped_column(primary_key=True)
    name: Mapped[str] = mapped_column(String(200))
    code: Mapped[str] = mapped_column(String(24), unique=True)
    # IES keeps its original auth_config.json so existing logins remain valid.
    credentials: Mapped[str | None] = mapped_column(String)


class CompanySequence(Base):
    __tablename__ = "company_sequences"

    company_id: Mapped[int] = mapped_column(ForeignKey("companies.id"), primary_key=True)
    document_type: Mapped[str] = mapped_column(String, primary_key=True)
    last_number: Mapped[int] = mapped_column()
