"""
Audit log model for compliance and security monitoring.
SEC-014: Comprehensive audit logging for all sensitive operations.
"""
from sqlalchemy import Column, String, DateTime, ForeignKey, Enum as SQLEnum, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from src.database import Base


class AuditAction(str, enum.Enum):
    """Audit action types."""
    CREATE = "create"
    UPDATE = "update"
    DELETE = "delete"
    LOGIN = "login"
    LOGOUT = "logout"
    LOGIN_FAILED = "login_failed"
    EXPORT = "export"
    ADMIN_ACTION = "admin_action"
    PRIVILEGE_ESCALATION = "privilege_escalation"
    CROSS_TENANT_ACCESS = "cross_tenant_access"


class AuditLog(Base):
    """Audit log for all sensitive operations."""
    __tablename__ = "audit_logs"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # SEC-014: Full context for audit logs
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=True, index=True)
    user_id = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=True, index=True)
    
    action = Column(SQLEnum(AuditAction), nullable=False, index=True)
    resource_type = Column(String(100), nullable=False, index=True)  # e.g., "order", "user"
    resource_id = Column(String(255), nullable=True)
    
    # Request context
    ip_address = Column(String(45), nullable=True)  # IPv6 support
    user_agent = Column(String(500), nullable=True)
    request_id = Column(String(255), nullable=True)  # Correlation ID
    
    # Action details
    details = Column(JSONB, nullable=True)  # Additional context
    outcome = Column(String(50), nullable=False, default="success")  # success, failure, denied
    
    # Justification for admin actions - SEC-007
    justification = Column(Text, nullable=True)
    
    # Timestamp
    created_at = Column(DateTime(timezone=True), server_default=func.now(), index=True)
    
    # Relationships
    tenant = relationship("Tenant")
    user = relationship("User")
    
    # Indexes for query performance
    __table_args__ = (
        {"postgresql_indexes": [
            "CREATE INDEX IF NOT EXISTS idx_audit_tenant_created ON audit_logs(tenant_id, created_at DESC)",
            "CREATE INDEX IF NOT EXISTS idx_audit_user_created ON audit_logs(user_id, created_at DESC)",
            "CREATE INDEX IF NOT EXISTS idx_audit_action_created ON audit_logs(action, created_at DESC)",
        ]}
    )
