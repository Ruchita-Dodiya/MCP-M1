"""
Authentication API endpoints.
SEC-001, SEC-002, SEC-003: Authentication and session management.
"""
from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.orm import Session
from datetime import timedelta
import structlog

from src.database import get_db
from src.auth.token import create_access_token, create_refresh_token, authenticate_user
from src.auth.password import verify_password
from src.models.user import User
from src.services.user_service import UserService
from src.validation.schemas import UserCreate, UserLogin
from src.config import settings
from src.models.audit import AuditLog, AuditAction

logger = structlog.get_logger()
router = APIRouter(prefix="/auth", tags=["authentication"])


@router.post("/register", status_code=status.HTTP_201_CREATED)
async def register(
    user_data: UserCreate,
    db: Session = Depends(get_db),
):
    """
    User registration endpoint.
    SEC-002: Password hashing in service layer.
    """
    try:
        user = UserService.create_user(
            db=db,
            email=user_data.email,
            password=user_data.password,
            full_name=user_data.full_name,
            tenant_id=user_data.tenant_id,
        )
        
        # Create access token
        access_token = create_access_token(data={"sub": str(user.id)})
        
        return {
            "access_token": access_token,
            "token_type": "bearer",
            "user": {
                "id": str(user.id),
                "email": user.email,
                "full_name": user.full_name,
            },
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.post("/login")
async def login(
    credentials: UserLogin,
    db: Session = Depends(get_db),
    request: Request = None,
):
    """
    User login endpoint.
    SEC-001: Authentication required.
    SEC-002: Password verification.
    SEC-014: Audit logging.
    """
    user = authenticate_user(credentials.email, credentials.password, db)
    
    if not user:
        # SEC-014: Log failed login attempt
        audit_log = AuditLog(
            action=AuditAction.LOGIN_FAILED,
            resource_type="user",
            ip_address=request.client.host if request and request.client else None,
            user_agent=request.headers.get("user-agent") if request else None,
            outcome="failure",
        )
        db.add(audit_log)
        db.commit()
        
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect email or password",
        )
    
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="User account is inactive",
        )
    
    # SEC-014: Log successful login
    audit_log = AuditLog(
        tenant_id=user.tenant_id,
        user_id=user.id,
        action=AuditAction.LOGIN,
        resource_type="user",
        ip_address=request.client.host if request and request.client else None,
        user_agent=request.headers.get("user-agent") if request else None,
        outcome="success",
    )
    db.add(audit_log)
    db.commit()
    
    # Create tokens
    access_token = create_access_token(data={"sub": str(user.id)})
    refresh_token = create_refresh_token(data={"sub": str(user.id)})
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "user": {
            "id": str(user.id),
            "email": user.email,
            "full_name": user.full_name,
            "tenant_id": str(user.tenant_id),
        },
    }
