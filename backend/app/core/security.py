
import secrets
from datetime import datetime, timedelta, timezone

from jose import jwt
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, VerificationError

from app.core.config import settings


# JWT configuration
ALGORITHM = "HS256"

# Argon2 password hashing
password_hasher = PasswordHasher()

# In-memory revoked token set (for real logout)
_revoked_tokens: set[str] = set()


def revoke_token(token: str) -> None:
    """Add a token to the revoked tokens blacklist."""
    _revoked_tokens.add(token)


def is_token_revoked(token: str) -> bool:
    """Check if token is in the revocation blacklist."""
    return token in _revoked_tokens


def generate_secure_token(nbytes: int = 32) -> str:
    """Generate a cryptographically secure random URL-safe token."""
    return secrets.token_urlsafe(nbytes)



def hash_password(password: str) -> str:
    """Securely hash a user's password."""
    return password_hasher.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:
    """Verify a password against its stored hash."""
    try:
        return password_hasher.verify(
            hashed_password,
            plain_password
        )
    except (VerifyMismatchError, VerificationError):
        return False


def create_access_token(
    user_id: int,
    expires_minutes: int | None = None
) -> str:
    """Create a signed JWT access token."""

    duration = (
        expires_minutes
        if expires_minutes is not None
        else settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )

    now = datetime.now(timezone.utc)
    expire = now + timedelta(
        minutes=duration
    )

    payload = {
        "sub": str(user_id),
        "exp": expire,
        "iat": now,
        "jti": secrets.token_hex(16)
    }

    return jwt.encode(
        payload,
        settings.SECRET_KEY,
        algorithm=ALGORITHM
    )


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT token."""
    return jwt.decode(
        token,
        settings.SECRET_KEY,
        algorithms=[ALGORITHM]
    )
