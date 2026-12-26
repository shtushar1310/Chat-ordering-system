import pytest
from sqlalchemy.orm import Session

from app.models import Order, OrderStatus
from app.schemas import OrderCreate
from app.services import orders as order_service


def test_create_order_persists_with_placed_status(db_session: Session) -> None:
    created = order_service.create_order(
        db_session, OrderCreate(item="Desk", quantity=1)
    )
    assert created.id is not None
    assert created.item == "Desk"
    assert created.quantity == 1
    assert created.status == OrderStatus.PLACED


def test_list_orders_returns_empty_then_sorted_by_id(db_session: Session) -> None:
    assert order_service.list_orders(db_session) == []

    first = order_service.create_order(db_session, OrderCreate(item="A", quantity=1))
    second = order_service.create_order(db_session, OrderCreate(item="B", quantity=2))

    result = order_service.list_orders(db_session)
    assert [o.id for o in result] == [first.id, second.id]


def test_get_order_returns_order_or_none(db_session: Session) -> None:
    created = order_service.create_order(
        db_session, OrderCreate(item="Chair", quantity=4)
    )
    found = order_service.get_order(db_session, created.id)
    assert found is not None
    assert found.id == created.id
    assert order_service.get_order(db_session, 9999) is None


def test_cancel_order_transitions_placed_to_cancelled(db_session: Session) -> None:
    created = order_service.create_order(
        db_session, OrderCreate(item="Lamp", quantity=1)
    )
    cancelled = order_service.cancel_order(db_session, created.id)
    assert cancelled is not None
    assert cancelled.status == OrderStatus.CANCELLED


def test_cancel_order_returns_none_when_missing(db_session: Session) -> None:
    assert order_service.cancel_order(db_session, 9999) is None


@pytest.mark.parametrize(
    "status",
    [OrderStatus.SHIPPED, OrderStatus.DELIVERED, OrderStatus.CANCELLED],
)
def test_cancel_order_rejects_non_placed_statuses(
    db_session: Session, status: OrderStatus
) -> None:
    order = Order(item="Headphones", quantity=1, status=status)
    db_session.add(order)
    db_session.commit()
    db_session.refresh(order)

    with pytest.raises(order_service.OrderCannotBeCancelledError) as exc_info:
        order_service.cancel_order(db_session, order.id)
    assert status.value in str(exc_info.value)
