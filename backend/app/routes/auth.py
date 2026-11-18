from fastapi import APIRouter
from pydantic import BaseModel, Field

from app.auth import login_token

router = APIRouter(prefix="/auth", tags=["Auth"])


class LoginRequest(BaseModel):
    company: str = Field(default="IES", max_length=24)
    password: str


class LoginResponse(BaseModel):
    token: str


@router.post("/login", response_model=LoginResponse)
def login(login_data: LoginRequest):
    return {"token": login_token(login_data.company, login_data.password)}
