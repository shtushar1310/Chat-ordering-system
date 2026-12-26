import pytest
from pydantic import ValidationError

from app.models import Order, OrderStatus
from app.schemas import OrderCreate, OrderRead


def test_order_create_valid() -> None:
    payload = OrderCreate(item="Keyboard", quantity=2)
    assert payload.item == "Keyboard"
    assert payload.quantity == 2


@pytest.mark.parametrize("quantity", [0, -1, -100])
def test_order_create_invalid_quantity(quantity: int) -> None:
    with pytest.raises(ValidationError):
        OrderCreate(item="Keyboard", quantity=quantity)


def test_order_create_empty_item() -> None:
    with pytest.raises(ValidationError):
        OrderCreate(item="", quantity=1)


def test_order_create_missing_fields() -> None:
    with pytest.raises(ValidationError):
        OrderCreate()  # type: ignore[call-arg]


def test_order_read_from_orm_model() -> None:
    order = Order(id=7, item="Mouse", quantity=3, status=OrderStatus.PLACED)
    schema = OrderRead.model_validate(order)
    assert schema.model_dump() == {
        "id": 7,
        "item": "Mouse",
        "quantity": 3,
        "status": OrderStatus.PLACED,
    }
