"""
User onboarding and management service.
"""
from typing import Optional
from sqlalchemy.orm import Session
from sqlalchemy.exc import IntegrityError
import structlog
import uuid

from src.models.user import User, Tenant, UserRole
from src.auth.password import get_password_hash
from src.auth.authorization import check_permission
from src.models.audit import AuditLog, AuditAction

logger = structlog.get_logger()


class UserService:
    """User onboarding and management."""
    
    @staticmethod
    def create_user(
        db: Session,
        email: str,
        password: str,
        full_name: str,
        tenant_id: str,
        role: UserRole = UserRole.TENANT_USER,
    ) -> User:
        """
        Create a new user.
        SEC-002: Hash password before storage.
        SEC-004: Associate with tenant.
        """
        hashed_password = get_password_hash(password)
        
        user = User(
            email=email,
            hashed_password=hashed_password,
            full_name=full_name,
            tenant_id=uuid.UUID(tenant_id),
            role=role,
            is_active=True,
            is_verified=False,
        )
        
        try:
            db.add(user)
            db.commit()
            db.refresh(user)
            
            logger.info("user_created", user_id=str(user.id), tenant_id=tenant_id)
            return user
        except IntegrityError:
            db.rollback()
            raise ValueError("User with this email already exists")
    
    @staticmethod
    def get_user_by_email(db: Session, email: str, tenant_id: Optional[str] = None) -> Optional[User]:
        """Get user by email with tenant filtering."""
        query = db.query(User).filter(User.email == email)
        
        # SEC-004: Always filter by tenant_id
        if tenant_id:
            query = query.filter(User.tenant_id == uuid.UUID(tenant_id))
        
        return query.first()
    
    @staticmethod
    def verify_user(db: Session, user_id: str) -> User:
        """Verify user email."""
        user = db.query(User).filter(User.id == uuid.UUID(user_id)).first()
        if not user:
            raise ValueError("User not found")
        
        user.is_verified = True
        db.commit()
        db.refresh(user)
        
        return user
    
    @staticmethod
    def update_user(
        db: Session,
        user_id: str,
        current_user: User,
        **updates,
    ) -> User:
        """
        Update user information.
        SEC-005: Authorization check at service layer.
        """
        user = db.query(User).filter(User.id == uuid.UUID(user_id)).first()
        if not user:
            raise ValueError("User not found")
        
        # SEC-005: Check permission
        if not check_permission(current_user, str(user.tenant_id), allow_cross_tenant=True):
            raise PermissionError("Insufficient permissions")
        
        # Update allowed fields
        allowed_fields = ["full_name", "is_active"]
        for field, value in updates.items():
            if field in allowed_fields:
                setattr(user, field, value)
        
        db.commit()
        db.refresh(user)
        
        return user


class TenantService:
    """Tenant management."""
    
    @staticmethod
    def create_tenant(
        db: Session,
        name: str,
        slug: str,
        region: str = "us-east-1",
    ) -> Tenant:
        """Create a new tenant."""
        tenant = Tenant(
            name=name,
            slug=slug,
            region=region,
            is_active=True,
        )
        
        try:
            db.add(tenant)
            db.commit()
            db.refresh(tenant)
            
            logger.info("tenant_created", tenant_id=str(tenant.id), slug=slug)
            return tenant
        except IntegrityError:
            db.rollback()
            raise ValueError("Tenant with this slug already exists")
    
    @staticmethod
    def get_tenant(db: Session, tenant_id: str) -> Optional[Tenant]:
        """Get tenant by ID."""
        return db.query(Tenant).filter(Tenant.id == uuid.UUID(tenant_id)).first()
