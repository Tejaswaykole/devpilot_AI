import re
from dataclasses import dataclass
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
import jwt
from jwt import InvalidTokenError, PyJWKClient

from app.core.config import settings

_INVALID_SEGMENT_RE = re.compile(r'[<>:"|?*\x00-\x1f]')
_bearer_scheme = HTTPBearer(auto_error=False)
_ACCEPTED_ALGORITHMS = ["HS256", "RS256", "ES256"]
_jwks_client: PyJWKClient | None = None


def _get_jwks_client() -> PyJWKClient:
    global _jwks_client
    if _jwks_client is None:
        jwks_url = f"{settings.supabase_url.rstrip('/')}/auth/v1/.well-known/jwks.json"
        _jwks_client = PyJWKClient(jwks_url, cache_keys=True)
    return _jwks_client


@dataclass(frozen=True)
class AuthenticatedUser:
    user_id: str
    access_token: str
    role: str = "authenticated"
    is_demo: bool = False


def verify_demo_jwt(token: str) -> tuple[str, str]:
    """Verify a backend-signed demo JWT. Only active when DEMO_AUTH_ENABLED=True."""
    if not settings.demo_auth_enabled or not settings.demo_auth_secret:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Demo authentication is disabled.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    try:
        payload = jwt.decode(
            token,
            settings.demo_auth_secret,
            algorithms=["HS256"],
            audience="devpilot-demo",
            issuer="devpilot-demo",
            options={"require": ["exp", "sub", "aud", "iss", "role"]},
        )
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Demo session expired. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid demo authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    sub = payload.get("sub")
    role = payload.get("role")
    if not sub or not role:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid demo token claims.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return str(sub), str(role)


def verify_supabase_jwt(token: str) -> str:
    """Verify a Supabase access token using JWKS (ES256/RS256) or HS256 secret."""
    expected_issuer = f"{settings.supabase_url.rstrip('/')}/auth/v1"
    try:
        header = jwt.get_unverified_header(token)
        alg = header.get("alg", "")
        if alg not in _ACCEPTED_ALGORITHMS:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Unsupported token signing algorithm.",
                headers={"WWW-Authenticate": "Bearer"},
            )

        if alg == "HS256":
            if not settings.supabase_jwt_secret:
                raise HTTPException(
                    status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
                    detail="HS256 token received but SUPABASE_JWT_SECRET is not configured.",
                )
            signing_key = settings.supabase_jwt_secret
        else:
            signing_key = _get_jwks_client().get_signing_key_from_jwt(token).key

        payload = jwt.decode(
            token,
            signing_key,
            algorithms=[alg],
            audience="authenticated",
            issuer=expected_issuer,
            options={"require": ["exp", "sub", "aud", "iss"]},
        )
    except HTTPException:
        raise
    except jwt.ExpiredSignatureError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please sign in again.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    except InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )

    sub = payload.get("sub")
    if not sub or not isinstance(sub, str):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token missing valid subject.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    return sub


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(_bearer_scheme),
) -> AuthenticatedUser:
    """Require and verify Authorization: Bearer <jwt>."""
    if credentials is None or credentials.scheme.lower() != "bearer" or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing authentication token.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    token = credentials.credentials
    if settings.demo_auth_enabled:
        try:
            unverified = jwt.decode(token, options={"verify_signature": False})
            if unverified.get("iss") == "devpilot-demo":
                user_id, role = verify_demo_jwt(token)
                return AuthenticatedUser(
                    user_id=user_id, access_token=token, role=role, is_demo=True
                )
        except InvalidTokenError:
            pass

    user_id = verify_supabase_jwt(token)
    return AuthenticatedUser(user_id=user_id, access_token=token)


def get_current_owner_id(user: AuthenticatedUser = Depends(get_current_user)) -> str:
    return user.user_id


def validate_relative_path(raw_path: str) -> str:
    """Validate and normalize a relative POSIX-style project file path."""
    if not raw_path or not raw_path.strip():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Path cannot be empty.",
        )

    normalized = raw_path.strip().replace("\\", "/")
    if normalized.startswith("/") or (len(normalized) >= 2 and normalized[1] == ":"):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Absolute paths are not allowed.",
        )

    parts = [p for p in normalized.split("/") if p != ""]
    if not parts:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Path cannot be empty.",
        )

    for part in parts:
        if part in (".", ".."):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Path traversal segments are not allowed.",
            )
        if _INVALID_SEGMENT_RE.search(part):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Invalid characters in path segment: {part}",
            )

    return "/".join(parts)
