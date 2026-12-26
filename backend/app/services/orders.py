from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Order, OrderStatus
from app.schemas import OrderCreate


def create_order(db: Session, order_in: OrderCreate) -> Order:
    """Create and persist a new order with status 'placed'."""
    order = Order(
        item=order_in.item,
        quantity=order_in.quantity,
        status=OrderStatus.PLACED,
    )
    db.add(order)
    db.commit()
    db.refresh(order)
    return order


def list_orders(db: Session) -> list[Order]:
    """Return all orders ordered by id."""
    return list(db.scalars(select(Order).order_by(Order.id)).all())


def get_order(db: Session, order_id: int) -> Order | None:
    """Return an order by id, or None if not found."""
    return db.get(Order, order_id)


class OrderCannotBeCancelledError(Exception):
    """Raised when attempting to cancel an order that is not in 'placed' status."""


def cancel_order(db: Session, order_id: int) -> Order | None:
    """Cancel a 'placed' order by id. Returns None if not found."""
    order = db.get(Order, order_id)
    if order is None:
        return None
    if order.status != OrderStatus.PLACED:
        raise OrderCannotBeCancelledError(
            f"Order {order_id} cannot be cancelled in status '{order.status.value}'"
        )
    order.status = OrderStatus.CANCELLED
    db.commit()
    db.refresh(order)
    return order
