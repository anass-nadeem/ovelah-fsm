from app.schemas.tenant import TenantInput
from pydantic import BaseModel, ConfigDict


class CustomerCreate(TenantInput):
    name: str
    requires_pr_number: bool = True


class CustomerUpdate(TenantInput):
    name: str | None = None
    requires_pr_number: bool | None = None


class CustomerResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    requires_pr_number: bool