"""Cryptographic hashing, JWT tokens, field encryption, and RBAC helpers."""

from __future__ import annotations

import base64
import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Callable, Dict, Iterable, Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.core.database import get_db

try:
    from cryptography.fernet import Fernet, InvalidToken
except ImportError:  # pragma: no cover - installed in requirements
    Fernet = None  # type: ignore
    InvalidToken = Exception  # type: ignore

bearer_scheme = HTTPBearer(auto_error=False)


def utcnow() -> datetime:
    """Return timezone-aware UTC timestamp."""
    return datetime.now(timezone.utc)


def _prehash_password(password: str) -> bytes:
    """Pre-hash with SHA-256 hex digest to avoid bcrypt's 72-byte truncation limit."""
    return hashlib.sha256(password.encode("utf-8")).hexdigest().encode("utf-8")


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt with per-password random salt."""
    salt = bcrypt.gensalt(rounds=12)
    return bcrypt.hashpw(_prehash_password(password), salt).decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a password against its stored bcrypt hash."""
    if not password_hash:
        return False
    try:
        return bcrypt.checkpw(_prehash_password(plain_password), password_hash.encode("utf-8"))
    except ValueError:
        return False


def hash_token(raw_token: str) -> str:
    """Return SHA-256 digest for single-use verification, reset, or refresh tokens."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def generate_secure_token(nbytes: int = 32) -> str:
    """Generate a URL-safe cryptographically random token."""
    return secrets.token_urlsafe(nbytes)


def encrypt_sensitive_text(plaintext: str) -> str:
    """Encrypt sensitive wellbeing text payloads at the application layer."""
    settings = get_settings()
    if Fernet is not None:
        token = Fernet(settings.fernet_key).encrypt(plaintext.encode("utf-8"))
        return f"fernet:{token.decode('utf-8')}"
    # Fallback authenticated stream obfuscation only if cryptography package is absent
    key = hashlib.sha256(settings.fernet_key).digest()
    raw = plaintext.encode("utf-8")
    xored = bytes(b ^ key[i % len(key)] for i, b in enumerate(raw))
    mac = hmac.new(key, xored, hashlib.sha256).hexdigest()
    return f"hmacxor:{mac}:{base64.urlsafe_b64encode(xored).decode('utf-8')}"


def decrypt_sensitive_text(ciphertext: str) -> str:
    """Decrypt application-encrypted wellbeing text payloads."""
    settings = get_settings()
    if ciphertext.startswith("fernet:") and Fernet is not None:
        payload = ciphertext.split(":", 1)[1].encode("utf-8")
        try:
            return Fernet(settings.fernet_key).decrypt(payload).decode("utf-8")
        except InvalidToken:
            return ""
    if ciphertext.startswith("hmacxor:"):
        _, mac, encoded = ciphertext.split(":", 2)
        key = hashlib.sha256(settings.fernet_key).digest()
        xored = base64.urlsafe_b64decode(encoded.encode("utf-8"))
        expected = hmac.new(key, xored, hashlib.sha256).hexdigest()
        if not hmac.compare_digest(mac, expected):
            return ""
        return bytes(b ^ key[i % len(key)] for i, b in enumerate(xored)).decode("utf-8")
    return ciphertext


def create_access_token(
    subject: str,
    role: str,
    extra_claims: Optional[Dict[str, Any]] = None,
    expires_delta: Optional[timedelta] = None,
) -> str:
    """Issue a signed JWT access token."""
    settings = get_settings()
    now = utcnow()
    expire = now + (expires_delta or timedelta(minutes=settings.access_token_expire_minutes))
    payload: Dict[str, Any] = {
        "sub": subject,
        "role": role,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire.timestamp()),
        "jti": secrets.token_hex(12),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def decode_access_token(token: str) -> Dict[str, Any]:
    """Validate and decode a JWT access token."""
    settings = get_settings()
    try:
        payload = jwt.decode(token, settings.secret_key, algorithms=["HS256"])
    except jwt.ExpiredSignatureError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session expired. Please sign in again.",
        ) from exc
    except jwt.InvalidTokenError as exc:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authentication token.",
        ) from exc
    if payload.get("type") != "access":
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid token type.",
        )
    return payload


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    """Resolve authenticated active user from Bearer token."""
    from app.models.user import User  # local import avoids circular dependency

    if credentials is None or not credentials.credentials:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Authentication required.",
        )
    payload = decode_access_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid session subject.",
        )
    user = db.query(User).filter(User.id == user_id, User.is_deleted.is_(False)).first()
    if user is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Account not found or removed.",
        )
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Your account is inactive or awaiting organization approval.",
        )
    return user


def get_optional_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
    db: Session = Depends(get_db),
):
    """Return authenticated user if valid Bearer header exists, else None."""
    if credentials is None or not credentials.credentials:
        return None
    try:
        return get_current_user(credentials=credentials, db=db)
    except HTTPException:
        return None


def require_roles(allowed_roles: Iterable[str]) -> Callable:
    """Create a FastAPI dependency enforcing role-based access control."""
    allowed = set(allowed_roles)

    def _checker(current_user=Depends(get_current_user)):
        if current_user.role not in allowed:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="You do not have permission to access this resource.",
            )
        return current_user

    return _checker
