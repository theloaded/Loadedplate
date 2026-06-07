"""Tests for Pydantic schema validation."""
import pytest
from pydantic import ValidationError

from loaded_plate_ops.app.db.schemas import (
    CustomerCreate,
    OrderCreate,
    RecipeCreate,
    CustomerCommunicationCreate,
)
from loaded_plate_ops.app.db.models import (
    OrderStatus,
    CommunicationType,
)


def test_customer_create_schema():
    """Valid CustomerCreate passes validation."""
    customer = CustomerCreate(
        name="Jane Smith",
        email="jane@example.com",
        phone="555-111-2222",
        customer_status="ACTIVE",
    )
    assert customer.name == "Jane Smith"
    assert customer.email == "jane@example.com"
    assert customer.customer_status == "ACTIVE"


def test_customer_create_missing_name():
    """CustomerCreate without name raises ValidationError."""
    with pytest.raises(ValidationError):
        CustomerCreate()  # name is required


def test_order_create_schema():
    """Valid OrderCreate passes validation."""
    order = OrderCreate(
        delivery_or_pickup="DELIVERY",
        order_status=OrderStatus.NEW,
    )
    assert order.delivery_or_pickup == "DELIVERY"
    assert order.order_status == OrderStatus.NEW


def test_order_status_enum():
    """OrderCreate with an invalid order_status raises ValidationError."""
    with pytest.raises(ValidationError):
        OrderCreate(order_status="INVALID_STATUS")


def test_recipe_create_schema():
    """Valid RecipeCreate passes validation."""
    recipe = RecipeCreate(
        meal_name="Grilled Chicken & Rice",
        active_status=True,
        yield_servings=4,
    )
    assert recipe.meal_name == "Grilled Chicken & Rice"
    assert recipe.yield_servings == 4


def test_communication_type_enum():
    """Valid CommunicationType value passes validation in CustomerCommunicationCreate."""
    comm = CustomerCommunicationCreate(
        communication_type=CommunicationType.ORDER_RECEIVED,
        channel="email",
    )
    assert comm.communication_type == CommunicationType.ORDER_RECEIVED
