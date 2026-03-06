"""
User and tenant models with tenant isolation.
SEC-004: All models include tenant_id for isolation.
"""
from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from src.database import Base


class UserRole(str, enum.Enum):
    """User roles with tenant and platform scopes."""
    # Tenant-scoped roles
    TENANT_ADMIN = "tenant_admin"
    TENANT_USER = "tenant_user"
    TENANT_VIEWER = "tenant_viewer"
    
    # Platform-scoped roles
    PLATFORM_ADMIN = "platform_admin"
    SUPPORT = "support"


class Tenant(Base):
    """Tenant model - represents an organization."""
    __tablename__ = "tenants"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    region = Column(String(50), nullable=False, default="us-east-1")
    is_active = Column(Boolean, default=True, nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    
    # Relationships
    users = relationship("User", back_populates="tenant", cascade="all, delete-orphan")
    orders = relationship("Order", back_populates="tenant", cascade="all, delete-orphan")


class User(Base):
    """User model with tenant association."""
    __tablename__ = "users"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    hashed_password = Column(String(255), nullable=False)  # SEC-002: Hashed password
    full_name = Column(String(255))
    is_active = Column(Boolean, default=True, nullable=False)
    is_verified = Column(Boolean, default=False, nullable=False)
    mfa_enabled = Column(Boolean, default=False, nullable=False)
    mfa_secret = Column(String(255), nullable=True)  # Encrypted in production
    
    # SEC-004: Tenant isolation - every user belongs to a tenant
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    
    # Role-based access control - SEC-006
    role = Column(SQLEnum(UserRole), nullable=False, default=UserRole.TENANT_USER)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    last_login = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="users")
    
    # Indexes for performance
    __table_args__ = (
        {"postgresql_indexes": [
            "CREATE INDEX IF NOT EXISTS idx_users_tenant_email ON users(tenant_id, email)",
        ]}
    )
