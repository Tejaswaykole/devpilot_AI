from datetime import datetime, timedelta, timezone
from fastapi import APIRouter, HTTPException, status
import jwt
from pydantic import BaseModel, Field

from app.core.config import settings

router = APIRouter(prefix="/api/v1/auth", tags=["auth"])

DEMO_ACCOUNTS: dict[str, dict[str, str]] = {
    "admin@demo.devpilot.local": {
        "password": "Admin@123",
        "role": "admin",
        "user_id": "demo-0000-0000-0000-000000000001",
    },
    "developer@demo.devpilot.local": {
        "password": "Dev@123",
        "role": "developer",
        "user_id": "demo-0000-0000-0000-000000000002",
    },
    "beginner@demo.devpilot.local": {
        "password": "Learn@123",
        "role": "beginner",
        "user_id": "demo-0000-0000-0000-000000000003",
    },
}


class DemoLoginRequest(BaseModel):
    email: str = Field(..., min_length=3)
    password: str = Field(..., min_length=1)


class DemoLoginResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    email: str
    role: str
    user_id: str
    mode: str = "demo"


@router.post("/demo-login", response_model=DemoLoginResponse)
def demo_login(payload: DemoLoginRequest) -> DemoLoginResponse:
    if not settings.demo_auth_enabled:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Demo authentication is disabled.",
        )
    if not settings.demo_auth_secret:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="DEMO_AUTH_SECRET is not configured.",
        )

    email = payload.email.strip().lower()
    account = DEMO_ACCOUNTS.get(email)
    if not account or account["password"] != payload.password:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid demo credentials.",
        )

    now = datetime.now(timezone.utc)
    token = jwt.encode(
        {
            "sub": account["user_id"],
            "email": email,
            "role": account["role"],
            "aud": "devpilot-demo",
            "iss": "devpilot-demo",
            "iat": now,
            "exp": now + timedelta(hours=8),
        },
        settings.demo_auth_secret,
        algorithm="HS256",
    )
    return DemoLoginResponse(
        access_token=token,
        email=email,
        role=account["role"],
        user_id=account["user_id"],
    )
