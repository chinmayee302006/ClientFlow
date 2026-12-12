from datetime import datetime, timedelta, timezone
import hashlib
import hmac
import secrets

import bcrypt
import jwt

from app.core.config import get_settings
from app.core.exceptions import AuthenticationError, ValidationError

MCP_TOKEN_PREFIX = "cf_mcp_"


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt."""
    password_bytes = password.encode("utf-8")
    if len(password_bytes) > 72:
        raise ValidationError("Password cannot exceed 72 UTF-8 bytes.")
    hashed = bcrypt.hashpw(password_bytes, bcrypt.gensalt())
    return hashed.decode("utf-8")


def verify_password(plain_password: str, password_hash: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    password_bytes = plain_password.encode("utf-8")
    if len(password_bytes) > 72:
        return False
    return bcrypt.checkpw(password_bytes, password_hash.encode("utf-8"))


def create_access_token(user_id: str, email: str) -> tuple[str, int]:
    """Create a signed JWT access token and return (token, expires_in_seconds)."""
    settings = get_settings()
    now = datetime.now(timezone.utc)
    expires_delta = timedelta(minutes=settings.jwt_access_token_expire_minutes)
    expire_at = now + expires_delta

    payload = {
        "sub": user_id,
        "email": email,
        "type": "access",
        "iat": int(now.timestamp()),
        "exp": int(expire_at.timestamp()),
    }
    token = jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)
    return token, int(expires_delta.total_seconds())


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT access token."""
    settings = get_settings()
    try:
        payload = jwt.decode(
            token,
            settings.jwt_secret_key,
            algorithms=[settings.jwt_algorithm],
            options={"require": ["sub", "exp", "type"]},
        )
    except jwt.ExpiredSignatureError as exc:
        raise AuthenticationError("Access token has expired.") from exc
    except jwt.InvalidTokenError as exc:
        raise AuthenticationError("Invalid access token.") from exc

    if payload.get("type") != "access":
        raise AuthenticationError("Invalid token type.")
    return payload


def generate_mcp_token() -> tuple[str, str, str]:
    """Generate a secure per-user MCP Bearer token.

    Returns:
        (raw_token, sha256_token_hash, last4_chars)
    """
    raw_token = f"{MCP_TOKEN_PREFIX}{secrets.token_urlsafe(32)}"
    token_hash = hash_mcp_token(raw_token)
    return raw_token, token_hash, raw_token[-4:]


def hash_mcp_token(raw_token: str) -> str:
    """Compute a SHA-256 hex digest of an MCP Bearer token."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def verify_mcp_token_hash(raw_token: str, expected_hash: str) -> bool:
    """Verify a raw MCP token against a stored SHA-256 digest in constant time."""
    candidate_hash = hash_mcp_token(raw_token)
    return hmac.compare_digest(candidate_hash, expected_hash)
