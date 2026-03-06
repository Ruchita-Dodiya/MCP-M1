"""
Order processing service with state machine.
SEC-021: Idempotent operations.
"""
from typing import List, Optional, Dict, Any
from sqlalchemy.orm import Session
from sqlalchemy import and_
from decimal import Decimal
import structlog
import uuid

from src.models.order import Order, OrderItem, OrderStatus
from src.models.user import User
from src.auth.authorization import check_permission
from src.models.audit import AuditLog, AuditAction

logger = structlog.get_logger()


class OrderService:
    """Order processing with state machine."""
    
    # Valid state transitions
    STATE_TRANSITIONS: Dict[OrderStatus, List[OrderStatus]] = {
        OrderStatus.DRAFT: [OrderStatus.SUBMITTED, OrderStatus.CANCELLED],
        OrderStatus.SUBMITTED: [OrderStatus.PROCESSING, OrderStatus.CANCELLED],
        OrderStatus.PROCESSING: [OrderStatus.COMPLETED, OrderStatus.CANCELLED],
        OrderStatus.COMPLETED: [OrderStatus.REFUNDED],
        OrderStatus.CANCELLED: [],
        OrderStatus.REFUNDED: [],
    }
    
    @staticmethod
    def create_order(
        db: Session,
        tenant_id: str,
        customer_email: str,
        customer_name: str,
        items: List[Dict[str, Any]],
        idempotency_key: Optional[str] = None,
        current_user: Optional[User] = None,
    ) -> Order:
        """
        Create a new order.
        SEC-004: Tenant isolation.
        SEC-021: Idempotency support.
        """
        # SEC-021: Check for existing order with same idempotency key
        if idempotency_key:
            existing = db.query(Order).filter(
                and_(
                    Order.tenant_id == uuid.UUID(tenant_id),
                    Order.idempotency_key == idempotency_key,
                )
            ).first()
            if existing:
                logger.info("idempotent_order_creation", order_id=str(existing.id))
                return existing
        
        # Calculate total
        total_amount = Decimal("0.00")
        order_items = []
        for item in items:
            quantity = int(item["quantity"])
            unit_price = Decimal(str(item["unit_price"]))
            total_price = unit_price * quantity
            total_amount += total_price
            
            order_items.append(OrderItem(
                product_id=item["product_id"],
                product_name=item["product_name"],
                quantity=quantity,
                unit_price=unit_price,
                total_price=total_price,
            ))
        
        # Generate order number
        order_number = f"ORD-{uuid.uuid4().hex[:8].upper()}"
        
        # Create order
        order = Order(
            tenant_id=uuid.UUID(tenant_id),
            order_number=order_number,
            status=OrderStatus.DRAFT,
            total_amount=total_amount,
            currency="USD",
            customer_email=customer_email,
            customer_name=customer_name,
            idempotency_key=idempotency_key,
            items=order_items,
        )
        
        db.add(order)
        db.commit()
        db.refresh(order)
        
        logger.info("order_created", order_id=str(order.id), tenant_id=tenant_id)
        return order
    
    @staticmethod
    def update_order_status(
        db: Session,
        order_id: str,
        new_status: OrderStatus,
        tenant_id: str,
        current_user: User,
    ) -> Order:
        """
        Update order status with state machine validation.
        SEC-004: Tenant isolation.
        SEC-005: Authorization check.
        """
        # SEC-004: Filter by tenant_id
        order = db.query(Order).filter(
            and_(
                Order.id == uuid.UUID(order_id),
                Order.tenant_id == uuid.UUID(tenant_id),
            )
        ).first()
        
        if not order:
            raise ValueError("Order not found")
        
        # SEC-005: Check permission
        if not check_permission(current_user, tenant_id):
            raise PermissionError("Insufficient permissions")
        
        # Validate state transition
        allowed_statuses = OrderService.STATE_TRANSITIONS.get(order.status, [])
        if new_status not in allowed_statuses:
            raise ValueError(
                f"Cannot transition from {order.status} to {new_status}. "
                f"Allowed: {allowed_statuses}"
            )
        
        # Optimistic locking - SEC-021: Prevent concurrent updates
        order.version += 1
        order.status = new_status
        
        db.commit()
        db.refresh(order)
        
        logger.info(
            "order_status_updated",
            order_id=str(order.id),
            old_status=order.status,
            new_status=new_status,
        )
        
        return order
    
    @staticmethod
    def get_order(
        db: Session,
        order_id: str,
        tenant_id: str,
        current_user: User,
    ) -> Order:
        """Get order with tenant isolation."""
        # SEC-004: Filter by tenant_id
        order = db.query(Order).filter(
            and_(
                Order.id == uuid.UUID(order_id),
                Order.tenant_id == uuid.UUID(tenant_id),
            )
        ).first()
        
        if not order:
            raise ValueError("Order not found")
        
        # SEC-005: Check permission
        if not check_permission(current_user, tenant_id):
            raise PermissionError("Insufficient permissions")
        
        return order
    
    @staticmethod
    def list_orders(
        db: Session,
        tenant_id: str,
        current_user: User,
        status: Optional[OrderStatus] = None,
        limit: int = 100,
        offset: int = 0,
    ) -> List[Order]:
        """List orders with tenant filtering."""
        # SEC-004: Always filter by tenant_id
        query = db.query(Order).filter(Order.tenant_id == uuid.UUID(tenant_id))
        
        if status:
            query = query.filter(Order.status == status)
        
        # SEC-005: Check permission
        if not check_permission(current_user, tenant_id):
            raise PermissionError("Insufficient permissions")
        
        return query.order_by(Order.created_at.desc()).limit(limit).offset(offset).all()
