from datetime import datetime, timedelta, timezone
from fastapi import HTTPException
from fastapi.testclient import TestClient
import jwt
import pytest

from app.core.config import settings
from app.core.security import verify_supabase_jwt
from app.main import app

client = TestClient(app)


def test_demo_login_disabled_by_default():
    prev = settings.demo_auth_enabled
    settings.demo_auth_enabled = False
    try:
        res = client.post(
            "/api/v1/auth/demo-login",
            json={"email": "admin@demo.devpilot.local", "password": "Admin@123"},
        )
        assert res.status_code == 403
    finally:
        settings.demo_auth_enabled = prev


@pytest.mark.parametrize(
    "email,password,expected_role",
    [
        ("admin@demo.devpilot.local", "Admin@123", "admin"),
        ("developer@demo.devpilot.local", "Dev@123", "developer"),
        ("beginner@demo.devpilot.local", "Learn@123", "beginner"),
    ],
)
def test_demo_login_all_accounts_and_token_isolation(email, password, expected_role):
    prev_enabled = settings.demo_auth_enabled
    prev_secret = settings.demo_auth_secret
    settings.demo_auth_enabled = True
    settings.demo_auth_secret = "unit-test-demo-secret-32-bytes-long"
    try:
        res = client.post("/api/v1/auth/demo-login", json={"email": email, "password": password})
        assert res.status_code == 200
        data = res.json()
        assert data["role"] == expected_role
        assert data["mode"] == "demo"

        # Demo token works on protected routes
        proj = client.get("/api/projects", headers={"Authorization": f"Bearer {data['access_token']}"})
        assert proj.status_code == 200

        # Demo token MUST be rejected by production Supabase JWT verifier
        with pytest.raises(HTTPException) as exc:
            verify_supabase_jwt(data["access_token"])
        assert exc.value.status_code == 401
    finally:
        settings.demo_auth_enabled = prev_enabled
        settings.demo_auth_secret = prev_secret


def test_demo_invalid_credentials_and_expired_token():
    prev_enabled = settings.demo_auth_enabled
    prev_secret = settings.demo_auth_secret
    settings.demo_auth_enabled = True
    settings.demo_auth_secret = "unit-test-demo-secret-32-bytes-long"
    try:
        bad = client.post(
            "/api/v1/auth/demo-login",
            json={"email": "admin@demo.devpilot.local", "password": "wrong"},
        )
        assert bad.status_code == 401

        expired = jwt.encode(
            {
                "sub": "demo-1",
                "role": "admin",
                "aud": "devpilot-demo",
                "iss": "devpilot-demo",
                "exp": datetime.now(timezone.utc) - timedelta(minutes=5),
            },
            settings.demo_auth_secret,
            algorithm="HS256",
        )
        res = client.get("/api/projects", headers={"Authorization": f"Bearer {expired}"})
        assert res.status_code == 401
    finally:
        settings.demo_auth_enabled = prev_enabled
        settings.demo_auth_secret = prev_secret
