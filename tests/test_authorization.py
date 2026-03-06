"""
Security tests for authorization.
SEC-005, SEC-006: Authorization and RBAC.
"""
import pytest
from src.models.user import UserRole
from src.auth.authorization import check_permission, require_permission
from src.utils.errors import SecurityError


def test_rbac_enforcement():
    """
    SEC-006: Test that RBAC is enforced with deny-by-default.
    """
    # Mock user objects for testing
    class MockUser:
        def __init__(self, tenant_id: str, role: UserRole):
            self.tenant_id = tenant_id
            self.role = role
    
    tenant_admin = MockUser("tenant1", UserRole.TENANT_ADMIN)
    regular_user = MockUser("tenant1", UserRole.TENANT_USER)
    other_tenant_user = MockUser("tenant2", UserRole.TENANT_USER)
    
    # Tenant admin should have access to their tenant
    assert check_permission(tenant_admin, "tenant1") is True
    
    # Regular user should have access to their tenant
    assert check_permission(regular_user, "tenant1") is True
    
    # User should not have access to other tenant
    assert check_permission(regular_user, "tenant2") is False
    
    # User should not have access to other tenant's resources
    assert check_permission(other_tenant_user, "tenant1") is False


def test_platform_admin_access():
    """
    SEC-007: Test that platform admins can access any tenant.
    """
    class MockUser:
        def __init__(self, tenant_id: str, role: UserRole):
            self.tenant_id = tenant_id
            self.role = role
    
    platform_admin = MockUser("tenant1", UserRole.PLATFORM_ADMIN)
    
    # Platform admin should have access to any tenant
    assert check_permission(platform_admin, "tenant1", allow_cross_tenant=True) is True
    assert check_permission(platform_admin, "tenant2", allow_cross_tenant=True) is True
