from pydantic import BaseModel, model_validator


class TenantInput(BaseModel):
    @model_validator(mode="before")
    @classmethod
    def reject_owner_override(cls, data):
        if isinstance(data, dict) and "company_id" in data:
            raise ValueError("Company is determined by the authenticated session.")
        return data
