import base64
import hashlib
from datetime import datetime, timedelta, timezone
from typing import Any, Dict, Optional, Set, Union
import bcrypt
from cryptography.fernet import Fernet, InvalidToken
from jose import jwt

from app.core.config import settings


# ---------------------------------------------------------------------------
# Role-Based Access Control (RBAC) Matrix
# ---------------------------------------------------------------------------
ROLE_PERMISSIONS: Dict[str, Set[str]] = {
    "SUPER_ADMIN": {
        "read:data",
        "read:audit",
        "manage:tenant",
        "manage:users",
        "manage:departments",
        "manage:agents",
        "manage:tools",
        "manage:integrations",
        "submit:tasks",
        "approve:tier2",
        "approve:tier3",
        "manage:memory",
        "run:evals",
    },
    "TENANT_ADMIN": {
        "read:data",
        "read:audit",
        "manage:tenant",
        "manage:users",
        "manage:departments",
        "manage:agents",
        "manage:tools",
        "manage:integrations",
        "submit:tasks",
        "approve:tier2",
        "approve:tier3",
        "manage:memory",
        "run:evals",
    },
    "DEPT_HEAD": {
        "read:data",
        "manage:departments",
        "manage:agents",
        "submit:tasks",
        "approve:tier2",
        "approve:tier3",
        "manage:memory",
        "run:evals",
    },
    "AGENT_OPERATOR": {
        "read:data",
        "submit:tasks",
        "approve:tier2",
        "manage:memory",
    },
    "AUDITOR": {
        "read:data",
        "read:audit",
    },
    "VIEWER": {
        "read:data",
    },
}


def has_permission(role: str, permission: str) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, set())


# ---------------------------------------------------------------------------
# Password Hashing (bcrypt)
# ---------------------------------------------------------------------------
def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verifies a plaintext password against a bcrypt hash."""
    password_bytes = plain_password.encode("utf-8")[:72]
    hashed_bytes = hashed_password.encode("utf-8")
    return bcrypt.checkpw(password_bytes, hashed_bytes)


def get_password_hash(password: str) -> str:
    """Generates a secure salted bcrypt hash for a given password."""
    password_bytes = password.encode("utf-8")[:72]
    salt = bcrypt.gensalt()
    return bcrypt.hashpw(password_bytes, salt).decode("utf-8")


# ---------------------------------------------------------------------------
# Secret Encryption (Fernet / AES-128-CBC + HMAC-SHA256 authenticated)
# ---------------------------------------------------------------------------
def _get_fernet() -> Fernet:
    raw = (settings.ENCRYPTION_KEY or settings.SECRET_KEY).encode("utf-8")
    digest = hashlib.sha256(raw).digest()
    key = base64.urlsafe_b64encode(digest)
    return Fernet(key)


def encrypt_secret(plaintext: str) -> str:
    if not plaintext:
        return ""
    return _get_fernet().encrypt(plaintext.encode("utf-8")).decode("utf-8")


def decrypt_secret(ciphertext: str) -> str:
    if not ciphertext:
        return ""
    try:
        return _get_fernet().decrypt(ciphertext.encode("utf-8")).decode("utf-8")
    except InvalidToken as exc:
        raise ValueError("Unable to decrypt stored secret; encryption key mismatch.") from exc


# ---------------------------------------------------------------------------
# JWT Tokens
# ---------------------------------------------------------------------------
def create_access_token(
    subject: Union[str, Any],
    tenant_id: Union[str, Any],
    role: str,
    expires_delta: Optional[timedelta] = None,
    extra_claims: Optional[Dict[str, Any]] = None,
) -> str:
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(minutes=settings.ACCESS_TOKEN_EXPIRE_MINUTES)
    )
    to_encode: Dict[str, Any] = {
        "exp": expire,
        "sub": str(subject),
        "tenant_id": str(tenant_id),
        "role": role,
        "type": "access",
    }
    if extra_claims:
        to_encode.update(extra_claims)
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(
    subject: Union[str, Any],
    tenant_id: Union[str, Any],
    role: str = "VIEWER",
    expires_delta: Optional[timedelta] = None,
) -> str:
    expire = datetime.now(timezone.utc) + (
        expires_delta or timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS)
    )
    to_encode = {
        "exp": expire,
        "sub": str(subject),
        "tenant_id": str(tenant_id),
        "role": role,
        "type": "refresh",
    }
    return jwt.encode(to_encode, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def decode_token(token: str) -> Dict[str, Any]:
    """Decodes and validates a JWT token signature and expiration."""
    return jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])


def canonical_hash(payload: Any) -> str:
    """Deterministic SHA-256 hash of a JSON-serializable payload."""
    import json
    encoded = json.dumps(payload, sort_keys=True, separators=(",", ":"), default=str).encode("utf-8")
    return hashlib.sha256(encoded).hexdigest()
