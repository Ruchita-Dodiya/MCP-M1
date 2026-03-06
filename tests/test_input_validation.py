"""
Security tests for input validation.
SEC-008, SEC-009: Input validation and injection prevention.
"""
import pytest
from src.validation.schemas import UserCreate, OrderCreate, OrderItemCreate
from pydantic import ValidationError


def test_password_validation():
    """
    SEC-008: Test password strength validation.
    """
    # Short password should fail
    with pytest.raises(ValidationError):
        UserCreate(
            email="test@example.com",
            password="short",  # Too short
            full_name="Test User",
            tenant_id="123",
        )
    
    # Valid password should pass
    user = UserCreate(
        email="test@example.com",
        password="password123",
        full_name="Test User",
        tenant_id="123",
    )
    assert user.password == "password123"


def test_order_validation():
    """
    SEC-008: Test order input validation.
    """
    # Empty items should fail
    with pytest.raises(ValidationError):
        OrderCreate(
            customer_email="customer@example.com",
            customer_name="Customer",
            items=[],  # Empty items
        )
    
    # Invalid price should fail
    with pytest.raises(ValidationError):
        OrderItemCreate(
            product_id="prod1",
            product_name="Product 1",
            quantity=1,
            unit_price=-10.00,  # Negative price
        )
    
    # Valid order should pass
    order = OrderCreate(
        customer_email="customer@example.com",
        customer_name="Customer",
        items=[
            {
                "product_id": "prod1",
                "product_name": "Product 1",
                "quantity": 1,
                "unit_price": 10.00,
            }
        ],
    )
    assert len(order.items) == 1
