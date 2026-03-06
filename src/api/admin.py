"""
Admin operations dashboard API endpoints.
SEC-007: Cross-tenant access with justification and audit logging.
"""
from fastapi import APIRouter, Depends, HTTPException, status, Query
from sqlalchemy.orm import Session
from typing import Optional
import structlog

from src.database import get_db
from src.auth.token import get_current_user
from src.auth.authorization import require_role, require_permission
from src.models.user import User, UserRole
from src.services.order_service import OrderService
from src.services.user_service import UserService, TenantService

logger = structlog.get_logger()
router = APIRouter(prefix="/api/admin", tags=["admin"])


@router.get("/tenants/{tenant_id}/orders")
async def get_tenant_orders(
    tenant_id: str,
    justification: str = Query(..., description="Justification for cross-tenant access"),
    current_user: User = Depends(require_role([UserRole.PLATFORM_ADMIN, UserRole.SUPPORT])),
    db: Session = Depends(get_db),
):
    """
    Get orders for a specific tenant (admin/support only).
    SEC-007: Cross-tenant access with justification.
    SEC-014: Audit logging.
    """
    # SEC-007: Require permission with justification
    require_permission(
        user=current_user,
        resource_tenant_id=tenant_id,
        allow_cross_tenant=True,
        justification=justification,
    )
    
    try:
        # Get a user from the tenant to pass to service
        tenant_user = db.query(User).filter(User.tenant_id == tenant_id).first()
        if not tenant_user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="Tenant not found",
            )
        
        orders = OrderService.list_orders(
            db=db,
            tenant_id=tenant_id,
            current_user=tenant_user,  # Service will check permissions
            limit=1000,
        )
        
        return {
            "tenant_id": tenant_id,
            "orders": [
                {
                    "id": str(order.id),
                    "order_number": order.order_number,
                    "status": order.status.value,
                    "total_amount": float(order.total_amount),
                    "created_at": order.created_at.isoformat(),
                }
                for order in orders
            ],
        }
    except PermissionError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )
