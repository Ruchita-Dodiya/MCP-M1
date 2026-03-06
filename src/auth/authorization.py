"""
Authorization and RBAC enforcement.
SEC-005, SEC-006, SEC-007: Role-based access control with tenant isolation.
"""
from typing import List, Optional
from fastapi import HTTPException, status, Depends
from sqlalchemy.orm import Session
import structlog

from src.models.user import User, UserRole
from src.database import get_db
from src.auth.token import get_current_user

logger = structlog.get_logger()


def require_role(allowed_roles: List[UserRole]):
    """
    Dependency to require specific roles.
    SEC-006: Deny-by-default, explicit permissions required.
    """
    def role_checker(current_user: User = Depends(get_current_user)) -> User:
        if current_user.role not in allowed_roles:
            logger.warning(
                "authorization_denied",
                user_id=str(current_user.id),
                user_role=current_user.role,
                required_roles=[r.value for r in allowed_roles],
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Insufficient permissions",
            )
        return current_user
    
    return role_checker


def require_tenant_access(tenant_id: str):
    """
    Verify user has access to specific tenant.
    SEC-004, SEC-005: Tenant isolation enforcement.
    """
    def tenant_checker(
        current_user: User = Depends(get_current_user),
        db: Session = Depends(get_db),
    ) -> User:
        # Platform admins and support can access any tenant - SEC-007
        if current_user.role in [UserRole.PLATFORM_ADMIN, UserRole.SUPPORT]:
            return current_user
        
        # Regular users can only access their own tenant
        if str(current_user.tenant_id) != tenant_id:
            logger.warning(
                "tenant_access_denied",
                user_id=str(current_user.id),
                user_tenant_id=str(current_user.tenant_id),
                requested_tenant_id=tenant_id,
            )
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Access denied to this tenant",
            )
        
        return current_user
    
    return tenant_checker


def check_permission(
    user: User,
    resource_tenant_id: str,
    required_role: Optional[UserRole] = None,
    allow_cross_tenant: bool = False,
) -> bool:
    """
    Check if user has permission to access a resource.
    SEC-005: Authorization at service layer.
    """
    # Platform admins have full access
    if user.role == UserRole.PLATFORM_ADMIN:
        return True
    
    # Support can access with cross-tenant flag - SEC-007
    if user.role == UserRole.SUPPORT and allow_cross_tenant:
        return True
    
    # Tenant-scoped access
    if str(user.tenant_id) != resource_tenant_id:
        return False
    
    # Role check if specified
    if required_role and user.role != required_role:
        return False
    
    return True


def require_permission(
    user: User,
    resource_tenant_id: str,
    required_role: Optional[UserRole] = None,
    allow_cross_tenant: bool = False,
    justification: Optional[str] = None,
) -> None:
    """
    Require permission or raise exception.
    SEC-007: Justification required for cross-tenant access.
    """
    if not check_permission(user, resource_tenant_id, required_role, allow_cross_tenant):
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )
    
    # SEC-007: Log cross-tenant access with justification
    if allow_cross_tenant and str(user.tenant_id) != resource_tenant_id:
        if not justification:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Justification required for cross-tenant access",
            )
        logger.info(
            "cross_tenant_access",
            user_id=str(user.id),
            user_tenant_id=str(user.tenant_id),
            accessed_tenant_id=resource_tenant_id,
            justification=justification,
        )
