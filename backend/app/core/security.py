import base64
import hashlib
import hmac
import re
import secrets
import uuid
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Tuple

import jwt
from argon2 import PasswordHasher
from argon2.exceptions import InvalidHashError, VerifyMismatchError

from app.core.config import settings

# Argon2id configuration (OWASP recommended defaults)
_password_hasher = PasswordHasher(
    time_cost=3,
    memory_cost=65536,  # 64 MiB
    parallelism=4,
    hash_len=32,
    salt_len=16,
)


def normalize_email(email: str) -> str:
    """Consistently trim and lowercase email addresses."""
    return email.strip().lower()


def validate_password_strength(password: str) -> str:
    """Enforce reasonable password strength rules."""
    if len(password) < 8:
        raise ValueError("Password must be at least 8 characters long.")
    if len(password) > 128:
        raise ValueError("Password cannot exceed 128 characters.")
    if not re.search(r"[A-Z]", password):
        raise ValueError("Password must include at least one uppercase letter.")
    if not re.search(r"[a-z]", password):
        raise ValueError("Password must include at least one lowercase letter.")
    if not re.search(r"\d", password):
        raise ValueError("Password must include at least one number.")
    if not re.search(r"[^A-Za-z0-9]", password):
        raise ValueError("Password must include at least one special character.")
    return password


def hash_password(password: str) -> str:
    """Hash a plaintext password using Argon2id."""
    return _password_hasher.hash(password)


def _verify_django_pbkdf2_sha256(plain_password: str, encoded: str) -> bool:
    """Verify legacy Django pbkdf2_sha256$<iterations>$<salt>$<hash> passwords without Django."""
    parts = encoded.split("$")
    if len(parts) != 4 or parts[0] != "pbkdf2_sha256":
        return False
    _, iterations_str, salt, expected_b64 = parts
    try:
        iterations = int(iterations_str)
    except ValueError:
        return False
    dk = hashlib.pbkdf2_hmac(
        "sha256",
        plain_password.encode("utf-8"),
        salt.encode("utf-8"),
        iterations,
    )
    computed_b64 = base64.b64encode(dk).decode("ascii")
    return hmac.compare_digest(computed_b64, expected_b64)


def verify_password(plain_password: str, stored_hash: str) -> Tuple[bool, bool]:
    """
    Verify a password against a stored hash.
    Returns (is_valid, needs_rehash).
    Supports Argon2id and legacy Django pbkdf2_sha256 hashes (flagged for upgrade).
    """
    if not stored_hash:
        return False, False

    if stored_hash.startswith("pbkdf2_sha256$"):
        valid = _verify_django_pbkdf2_sha256(plain_password, stored_hash)
        return valid, valid

    try:
        _password_hasher.verify(stored_hash, plain_password)
        needs_rehash = _password_hasher.check_needs_rehash(stored_hash)
        return True, needs_rehash
    except (VerifyMismatchError, InvalidHashError):
        return False, False


def generate_opaque_token(nbytes: int = 32) -> str:
    """Generate a cryptographically secure URL-safe random token."""
    return secrets.token_urlsafe(nbytes)


def hash_token(raw_token: str) -> str:
    """Compute a deterministic SHA-256 hex digest for storing tokens safely at rest."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


def ensure_utc(dt: datetime) -> datetime:
    """Normalize naive datetimes returned by SQLite to timezone-aware UTC."""
    if dt.tzinfo is None:
        return dt.replace(tzinfo=timezone.utc)
    return dt.astimezone(timezone.utc)


def create_access_token(user_id: int, email: str) -> Tuple[str, datetime]:
    """Create a short-lived signed JWT access token."""
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.access_token_expire_minutes)
    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "email": email,
        "type": "access",
        "jti": str(uuid.uuid4()),
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    token = jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)
    return token, expires_at


def decode_access_token(token: str) -> Dict[str, Any]:
    """Decode and validate an access JWT token."""
    payload = jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "exp", "type"]},
    )
    if payload.get("type") != "access":
        raise jwt.InvalidTokenError("Invalid token type.")
    return payload


def create_receipt_access_token(user_id: int, relative_path: str) -> str:
    """Create a short-lived scoped token allowing authorized receipt preview/download."""
    now = datetime.now(timezone.utc)
    expires_at = now + timedelta(minutes=settings.receipt_token_expire_minutes)
    payload: Dict[str, Any] = {
        "sub": str(user_id),
        "path": relative_path.replace("\\", "/"),
        "type": "receipt",
        "iat": int(now.timestamp()),
        "exp": int(expires_at.timestamp()),
    }
    return jwt.encode(payload, settings.secret_key, algorithm=settings.jwt_algorithm)


def decode_receipt_access_token(token: str) -> Dict[str, Any]:
    """Decode and validate a receipt access JWT token."""
    payload = jwt.decode(
        token,
        settings.secret_key,
        algorithms=[settings.jwt_algorithm],
        options={"require": ["sub", "path", "exp", "type"]},
    )
    if payload.get("type") != "receipt":
        raise jwt.InvalidTokenError("Invalid receipt token type.")
    return payload
