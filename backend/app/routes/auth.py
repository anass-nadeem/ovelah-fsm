from fastapi import APIRouter, Request
from app.accounts import throttle
from pydantic import BaseModel, Field

from app.auth import login_token

router = APIRouter(prefix="/auth", tags=["Auth"])


class LoginRequest(BaseModel):
    company: str = Field(default="IES", max_length=24)
    password: str = Field(max_length=256)


class LoginResponse(BaseModel):
    token: str


@router.post("/login", response_model=LoginResponse)
def login(login_data: LoginRequest, request: Request):
    throttle("shared-login|" + (request.client.host if request.client else "unknown"), 50)
    return {"token": login_token(login_data.company, login_data.password)}
