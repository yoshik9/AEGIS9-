"""
Security Utilities
-------------------
Centralises all security-related helpers: JWT encoding/decoding,
password hashing, and token validation.

Currently a stub — implement this in the authentication phase.
All routes that require auth will import from here rather than
rolling their own crypto, keeping the logic in one auditable place.
"""

from app.core.config import get_settings

settings = get_settings()


def create_access_token(subject: str, expires_delta_minutes: int = 60) -> str:
    """
    Create a signed JWT access token.
    Implement using python-jose or PyJWT in Phase 3 (auth).
    """
    raise NotImplementedError("JWT signing will be implemented in the auth phase")


def decode_access_token(token: str) -> dict:
    """
    Decode and verify a JWT token.
    Raises an appropriate HTTPException on failure.
    """
    raise NotImplementedError("JWT decoding will be implemented in the auth phase")


def hash_password(plain: str) -> str:
    """Hash a plain-text password using bcrypt."""
    raise NotImplementedError("Password hashing will be implemented in the auth phase")


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plain-text password against a stored hash."""
    raise NotImplementedError("Password verification will be implemented in the auth phase")
