import logging

import httpx
from langchain_core.tools import tool

from app.client import (
    cancel_order_request,
    create_order_request,
    get_order_request,
    timed_call,
)

logger = logging.getLogger(__name__)


@tool
def create_order(item: str, quantity: int) -> str:
    """Create a new order for an item and positive quantity."""
    try:
        order, latency_ms = timed_call(create_order_request, item, quantity)
        logger.info(
            "tool=create_order args=%s latency_ms=%s",
            {"item": item, "quantity": quantity},
            latency_ms,
        )
        return (
            f"Order #{order['id']} placed for {order['quantity']}x {order['item']} "
            f"(status: {order['status']})."
        )
    except (RuntimeError, httpx.HTTPError) as exc:
        logger.warning("tool=create_order error=%s", exc)
        return f"Could not create order: {exc}"


@tool
def track_order(order_id: int) -> str:
    """Look up the current status of an existing order by its ID."""
    try:
        order, latency_ms = timed_call(get_order_request, order_id)
        logger.info(
            "tool=track_order args=%s latency_ms=%s",
            {"order_id": order_id},
            latency_ms,
        )
        return (
            f"Order #{order['id']} ({order['quantity']}x {order['item']}) "
            f"has status: {order['status']}."
        )
    except (RuntimeError, httpx.HTTPError) as exc:
        logger.warning("tool=track_order error=%s", exc)
        return f"Could not track order #{order_id}: {exc}"


@tool
def cancel_order(order_id: int) -> str:
    """Cancel an existing order by its ID. Only placed orders can be cancelled."""
    try:
        order, latency_ms = timed_call(cancel_order_request, order_id)
        logger.info(
            "tool=cancel_order args=%s latency_ms=%s",
            {"order_id": order_id},
            latency_ms,
        )
        return f"Order #{order['id']} has been cancelled (status: {order['status']})."
    except (RuntimeError, httpx.HTTPError) as exc:
        logger.warning("tool=cancel_order error=%s", exc)
        return f"Could not cancel order #{order_id}: {exc}"


ALL_TOOLS = [create_order, track_order, cancel_order]

