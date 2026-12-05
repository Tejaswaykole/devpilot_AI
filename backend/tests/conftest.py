from datetime import datetime, timedelta, timezone
import jwt
import pytest

from app.core.config import settings
from app.core.rate_limit import ai_rate_limiter

TEST_JWT_SECRET = "test-jwt-secret-minimum-32-bytes-long"


@pytest.fixture(autouse=True)
def configure_test_auth():
    settings.app_env = "test"
    settings.supabase_jwt_secret = TEST_JWT_SECRET
    settings.execution_enabled = False
    settings.demo_auth_enabled = False
    ai_rate_limiter.reset()
    yield
    ai_rate_limiter.reset()


def make_auth_headers(user_id: str = "user-1", expired: bool = False) -> dict[str, str]:
    now = datetime.now(timezone.utc)
    exp = now - timedelta(minutes=5) if expired else now + timedelta(minutes=30)
    token = jwt.encode(
        {
            "sub": user_id,
            "aud": "authenticated",
            "iss": f"{settings.supabase_url.rstrip('/')}/auth/v1",
            "exp": exp,
        },
        TEST_JWT_SECRET,
        algorithm="HS256",
    )
    return {"Authorization": f"Bearer {token}"}
