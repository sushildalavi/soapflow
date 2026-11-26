"""
JWT Authentication utilities for SOAPFlow.
Handles token creation, verification, and password hashing.
Supports three roles: admin, doctor, nurse.
"""
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from pydantic import BaseModel
from app.core.config import settings

# ─── Configuration ────────────────────────────────────────────────────────────
ALGORITHM = "HS256"
ACCESS_TOKEN_EXPIRE_MINUTES = 60
REFRESH_TOKEN_EXPIRE_DAYS = 7
MIN_JWT_SECRET_KEY_LENGTH = 32

VALID_ROLES = {"admin", "doctor", "nurse"}

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")
bearer_scheme = HTTPBearer(auto_error=False)


def _get_jwt_secret_key() -> str:
    """Return the configured JWT key or fail with an actionable message."""
    secret_key = settings.jwt_secret_key.get_secret_value().strip()
    if not secret_key:
        raise RuntimeError(
            "JWT_SECRET_KEY is not configured. Set it in backend/.env or the "
            "process environment before using JWT authentication."
        )
    if len(secret_key) < MIN_JWT_SECRET_KEY_LENGTH:
        raise RuntimeError(
            "JWT_SECRET_KEY must be at least 32 characters long; generate a "
            "unique value for this environment."
        )
    return secret_key


def require_jwt_configured() -> None:
    """Answer 503 before an auth route does any work if no usable key is set."""
    try:
        _get_jwt_secret_key()
    except RuntimeError as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=str(exc),
        ) from exc


# ─── Schemas ─────────────────────────────────────────────────────────────────

class TokenData(BaseModel):
    user_id: int
    email: str
    role: str


class TokenResponse(BaseModel):
    access_token: str
    refresh_token: str
    token_type: str = "bearer"
    expires_in: int = ACCESS_TOKEN_EXPIRE_MINUTES * 60


# ─── Password Utilities ───────────────────────────────────────────────────────

def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    return pwd_context.verify(plain, hashed)


# ─── Token Utilities ──────────────────────────────────────────────────────────

def _encode_token(data: dict, token_type: str, lifetime: timedelta) -> str:
    payload = data.copy()
    # RFC 7519 defines "sub" as a string, and python-jose rejects anything else
    # at decode time.
    if "sub" in payload:
        payload["sub"] = str(payload["sub"])
    expire = datetime.now(timezone.utc) + lifetime
    payload.update({"exp": expire, "type": token_type})
    return jwt.encode(payload, _get_jwt_secret_key(), algorithm=ALGORITHM)


def create_access_token(data: dict, expires_delta: Optional[timedelta] = None) -> str:
    return _encode_token(
        data, "access", expires_delta or timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
    )


def create_refresh_token(data: dict) -> str:
    return _encode_token(data, "refresh", timedelta(days=REFRESH_TOKEN_EXPIRE_DAYS))


def decode_token(token: str) -> dict:
    try:
        return jwt.decode(token, _get_jwt_secret_key(), algorithms=[ALGORITHM])
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token.",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ─── FastAPI Dependencies ─────────────────────────────────────────────────────

def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> TokenData:
    if not credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
            headers={"WWW-Authenticate": "Bearer"},
        )
    payload = decode_token(credentials.credentials)
    if payload.get("type") != "access":
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid token type.")
    return TokenData(
        user_id=payload["sub"],
        email=payload["email"],
        role=payload["role"],
    )


def require_role(*roles: str):
    """Dependency factory — restricts endpoint to specific roles."""
    def _check(current_user: TokenData = Depends(get_current_user)) -> TokenData:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied. Required role: {' or '.join(roles)}.",
            )
        return current_user
    return _check


# Role-specific dependencies
require_admin = require_role("admin")
require_doctor_or_admin = require_role("doctor", "admin")
require_any_role = require_role("admin", "doctor", "nurse")
