"""
Pydantic schemas for input validation.
SEC-008: Allowlist approach, type checking, length validation.
"""
from typing import List, Optional, Dict, Any
from pydantic import BaseModel, EmailStr, Field, field_validator, model_validator
from datetime import datetime
from decimal import Decimal

from src.models.order import OrderStatus
from src.models.user import UserRole


class UserCreate(BaseModel):
    """User registration schema."""
    email: EmailStr
    password: str = Field(..., min_length=8, max_length=128)
    full_name: str = Field(..., min_length=1, max_length=255)
    tenant_id: str
    
    @field_validator("password")
    @classmethod
    def validate_password(cls, v: str) -> str:
        """SEC-008: Password strength validation."""
        if len(v) < 8:
            raise ValueError("Password must be at least 8 characters")
        # Add more password strength checks as needed
        return v


class UserLogin(BaseModel):
    """User login schema."""
    email: EmailStr
    password: str = Field(..., max_length=128)


class OrderItemCreate(BaseModel):
    """Order item schema."""
    product_id: str = Field(..., min_length=1, max_length=255)
    product_name: str = Field(..., min_length=1, max_length=255)
    quantity: int = Field(..., gt=0, le=1000)
    unit_price: Decimal = Field(..., gt=0, decimal_places=2)
    
    @model_validator(mode="after")
    def validate_price(self) -> "OrderItemCreate":
        """SEC-008: Validate price format."""
        if self.unit_price < 0:
            raise ValueError("Unit price must be positive")
        return self


class OrderCreate(BaseModel):
    """Order creation schema."""
    customer_email: EmailStr
    customer_name: str = Field(..., min_length=1, max_length=255)
    items: List[OrderItemCreate] = Field(..., min_length=1, max_length=100)
    idempotency_key: Optional[str] = Field(None, max_length=255)
    shipping_address: Optional[Dict[str, Any]] = None
    billing_address: Optional[Dict[str, Any]] = None
    
    @field_validator("items")
    @classmethod
    def validate_items(cls, v: List[OrderItemCreate]) -> List[OrderItemCreate]:
        """SEC-008: Validate item count."""
        if len(v) == 0:
            raise ValueError("Order must have at least one item")
        if len(v) > 100:
            raise ValueError("Order cannot have more than 100 items")
        return v


class OrderUpdateStatus(BaseModel):
    """Order status update schema."""
    status: OrderStatus
    
    @field_validator("status")
    @classmethod
    def validate_status(cls, v: OrderStatus) -> OrderStatus:
        """SEC-008: Validate status value."""
        return v


class AnalyticsQuery(BaseModel):
    """Analytics query schema."""
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    
    @model_validator(mode="after")
    def validate_dates(self) -> "AnalyticsQuery":
        """SEC-008: Validate date range."""
        if self.start_date and self.end_date:
            if self.start_date > self.end_date:
                raise ValueError("Start date must be before end date")
            # Limit date range to prevent abuse
            if (self.end_date - self.start_date).days > 365:
                raise ValueError("Date range cannot exceed 365 days")
        return self


class ExportRequest(BaseModel):
    """Export request schema."""
    format: str = Field(default="csv", pattern="^(csv|json|pdf)$")
    start_date: Optional[datetime] = None
    end_date: Optional[datetime] = None
    
    @field_validator("format")
    @classmethod
    def validate_format(cls, v: str) -> str:
        """SEC-008: Allowlist export formats."""
        allowed = ["csv", "json", "pdf"]
        if v not in allowed:
            raise ValueError(f"Format must be one of {allowed}")
        return v
