"""
Order processing API endpoints.
SEC-004, SEC-005, SEC-021: Tenant isolation, authorization, idempotency.
"""
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from typing import List
import structlog

from src.database import get_db
from src.auth.token import get_current_user
from src.models.user import User
from src.models.order import Order, OrderStatus
from src.services.order_service import OrderService
from src.validation.schemas import OrderCreate, OrderUpdateStatus
from src.database import get_tenant_context

logger = structlog.get_logger()
router = APIRouter(prefix="/api/orders", tags=["orders"])


@router.post("", status_code=status.HTTP_201_CREATED, response_model=dict)
async def create_order(
    order_data: OrderCreate,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Create a new order.
    SEC-004: Tenant isolation.
    SEC-021: Idempotency support.
    """
    tenant_id = str(current_user.tenant_id)
    
    try:
        order = OrderService.create_order(
            db=db,
            tenant_id=tenant_id,
            customer_email=order_data.customer_email,
            customer_name=order_data.customer_name,
            items=[item.model_dump() for item in order_data.items],
            idempotency_key=order_data.idempotency_key,
            current_user=current_user,
        )
        
        return {
            "id": str(order.id),
            "order_number": order.order_number,
            "status": order.status.value,
            "total_amount": float(order.total_amount),
            "created_at": order.created_at.isoformat(),
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )


@router.get("/{order_id}", response_model=dict)
async def get_order(
    order_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Get order by ID.
    SEC-004: Tenant isolation.
    SEC-005: Authorization check.
    """
    tenant_id = str(current_user.tenant_id)
    
    try:
        order = OrderService.get_order(
            db=db,
            order_id=order_id,
            tenant_id=tenant_id,
            current_user=current_user,
        )
        
        return {
            "id": str(order.id),
            "order_number": order.order_number,
            "status": order.status.value,
            "total_amount": float(order.total_amount),
            "customer_email": order.customer_email,
            "items": [
                {
                    "product_id": item.product_id,
                    "product_name": item.product_name,
                    "quantity": item.quantity,
                    "unit_price": float(item.unit_price),
                }
                for item in order.items
            ],
            "created_at": order.created_at.isoformat(),
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(e),
        )
    except PermissionError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )


@router.put("/{order_id}/status", response_model=dict)
async def update_order_status(
    order_id: str,
    status_data: OrderUpdateStatus,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    Update order status.
    SEC-004: Tenant isolation.
    SEC-005: Authorization check.
    """
    tenant_id = str(current_user.tenant_id)
    
    try:
        order = OrderService.update_order_status(
            db=db,
            order_id=order_id,
            new_status=status_data.status,
            tenant_id=tenant_id,
            current_user=current_user,
        )
        
        return {
            "id": str(order.id),
            "status": order.status.value,
            "updated_at": order.updated_at.isoformat() if order.updated_at else None,
        }
    except ValueError as e:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(e),
        )
    except PermissionError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )


@router.get("", response_model=List[dict])
async def list_orders(
    status_filter: OrderStatus | None = None,
    limit: int = 100,
    offset: int = 0,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    """
    List orders for current tenant.
    SEC-004: Tenant isolation.
    """
    tenant_id = str(current_user.tenant_id)
    
    try:
        orders = OrderService.list_orders(
            db=db,
            tenant_id=tenant_id,
            current_user=current_user,
            status=status_filter,
            limit=min(limit, 1000),  # Cap limit
            offset=offset,
        )
        
        return [
            {
                "id": str(order.id),
                "order_number": order.order_number,
                "status": order.status.value,
                "total_amount": float(order.total_amount),
                "created_at": order.created_at.isoformat(),
            }
            for order in orders
        ]
    except PermissionError:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Insufficient permissions",
        )
