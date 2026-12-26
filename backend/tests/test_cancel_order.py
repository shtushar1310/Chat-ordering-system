from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.models import Order, OrderStatus


def test_cancel_placed_order(client: TestClient) -> None:
    """BE-05: Cancel a 'placed' order returns 200 with status 'cancelled'."""
    created = client.post("/orders", json={"item": "Monitor", "quantity": 1}).json()

    response = client.post(f"/orders/{created['id']}/cancel")
    assert response.status_code == 200
    data = response.json()
    assert data["id"] == created["id"]
    assert data["status"] == "cancelled"


def test_cancel_shipped_order(client: TestClient, db_session: Session) -> None:
    """BE-06: Cancel a 'shipped' order returns 409 with the shared error shape."""
    order = Order(item="Laptop", quantity=1, status=OrderStatus.SHIPPED)
    db_session.add(order)
    db_session.commit()
    db_session.refresh(order)

    response = client.post(f"/orders/{order.id}/cancel")
    assert response.status_code == 409
    data = response.json()
    assert data["error"]["code"] == "HTTP_409"
    assert "shipped" in data["error"]["message"]


def test_cancel_unknown_order(client: TestClient) -> None:
    """Cancelling an unknown order returns 404 with the shared error shape."""
    response = client.post("/orders/999/cancel")
    assert response.status_code == 404
    data = response.json()
    assert data["error"]["code"] == "HTTP_404"
    assert "999" in data["error"]["message"]


def test_cancel_already_cancelled_order(client: TestClient) -> None:
    """Cancelling an already cancelled order returns 409."""
    created = client.post("/orders", json={"item": "Mouse", "quantity": 2}).json()
    assert client.post(f"/orders/{created['id']}/cancel").status_code == 200

    response = client.post(f"/orders/{created['id']}/cancel")
    assert response.status_code == 409
    assert response.json()["error"]["code"] == "HTTP_409"
