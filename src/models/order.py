"""
Order models with tenant isolation and state machine.
SEC-004: All orders include tenant_id for isolation.
"""
from sqlalchemy import Column, String, Numeric, DateTime, ForeignKey, Enum as SQLEnum, Integer
from sqlalchemy.dialects.postgresql import UUID, JSONB
from sqlalchemy.orm import relationship
from sqlalchemy.sql import func
import uuid
import enum

from src.database import Base


class OrderStatus(str, enum.Enum):
    """Order state machine - SEC-021: Idempotent operations."""
    DRAFT = "draft"
    SUBMITTED = "submitted"
    PROCESSING = "processing"
    COMPLETED = "completed"
    CANCELLED = "cancelled"
    REFUNDED = "refunded"


class Order(Base):
    """Order model with tenant isolation."""
    __tablename__ = "orders"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    
    # SEC-004: Tenant isolation - every order belongs to a tenant
    tenant_id = Column(UUID(as_uuid=True), ForeignKey("tenants.id"), nullable=False, index=True)
    
    # Order details
    order_number = Column(String(50), unique=True, nullable=False, index=True)
    status = Column(SQLEnum(OrderStatus), nullable=False, default=OrderStatus.DRAFT, index=True)
    total_amount = Column(Numeric(10, 2), nullable=False)
    currency = Column(String(3), default="USD", nullable=False)
    
    # Customer information
    customer_email = Column(String(255), nullable=False)
    customer_name = Column(String(255))
    
    # Shipping information
    shipping_address = Column(JSONB, nullable=True)
    billing_address = Column(JSONB, nullable=True)
    
    # Integration tracking
    payment_gateway_transaction_id = Column(String(255), nullable=True)
    shipping_provider_tracking_id = Column(String(255), nullable=True)
    
    # Idempotency - SEC-021
    idempotency_key = Column(String(255), unique=True, nullable=True, index=True)
    
    # Version for optimistic locking - prevents concurrent update issues
    version = Column(Integer, default=1, nullable=False)
    
    # Metadata
    metadata = Column(JSONB, nullable=True)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
    completed_at = Column(DateTime(timezone=True), nullable=True)
    
    # Relationships
    tenant = relationship("Tenant", back_populates="orders")
    items = relationship("OrderItem", back_populates="order", cascade="all, delete-orphan")
    
    # Indexes for performance
    __table_args__ = (
        {"postgresql_indexes": [
            "CREATE INDEX IF NOT EXISTS idx_orders_tenant_status ON orders(tenant_id, status)",
            "CREATE INDEX IF NOT EXISTS idx_orders_tenant_created ON orders(tenant_id, created_at DESC)",
        ]}
    )


class OrderItem(Base):
    """Order item model."""
    __tablename__ = "order_items"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    order_id = Column(UUID(as_uuid=True), ForeignKey("orders.id"), nullable=False, index=True)
    
    # Product information
    product_id = Column(String(255), nullable=False)
    product_name = Column(String(255), nullable=False)
    quantity = Column(Integer, nullable=False)
    unit_price = Column(Numeric(10, 2), nullable=False)
    total_price = Column(Numeric(10, 2), nullable=False)
    
    # Timestamps
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    
    # Relationships
    order = relationship("Order", back_populates="items")
