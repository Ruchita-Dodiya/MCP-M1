"""
Security tests for authentication.
SEC-001, SEC-002: Authentication and password security.
"""
import pytest
from sqlalchemy.orm import Session
from src.auth.password import get_password_hash, verify_password
from src.auth.token import create_access_token, verify_token
from src.database import SessionLocal


def test_password_hashing():
    """
    SEC-002: Test that passwords are hashed, not stored in plaintext.
    """
    password = "test_password_123"
    hashed = get_password_hash(password)
    
    # Hash should be different from plaintext
    assert hashed != password
    assert len(hashed) > 50  # bcrypt hashes are long
    
    # Should be able to verify
    assert verify_password(password, hashed) is True
    assert verify_password("wrong_password", hashed) is False


def test_token_creation_and_verification():
    """
    SEC-001, SEC-003: Test JWT token creation and verification.
    """
    data = {"sub": "user123"}
    token = create_access_token(data)
    
    # Token should be a string
    assert isinstance(token, str)
    assert len(token) > 0
    
    # Should be able to verify
    payload = verify_token(token)
    assert payload["sub"] == "user123"
    assert "exp" in payload


def test_invalid_token_rejection():
    """
    SEC-001: Test that invalid tokens are rejected.
    """
    from fastapi import HTTPException
    
    # Invalid token should raise exception
    with pytest.raises(HTTPException):
        verify_token("invalid_token_string")
    
    # Empty token should raise exception
    with pytest.raises(HTTPException):
        verify_token("")
