"""
Password hashing and verification.
SEC-002: Strong password hashing with bcrypt/Argon2.
"""
from passlib.context import CryptContext
import structlog

logger = structlog.get_logger()

# SEC-002: Use bcrypt with appropriate cost factor
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a password against its hash."""
    return pwd_context.verify(plain_password, hashed_password)


def get_password_hash(password: str) -> str:
    """
    Hash a password using bcrypt.
    SEC-002: Never store plaintext passwords.
    """
    return pwd_context.hash(password)
