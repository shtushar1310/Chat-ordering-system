from fastapi.testclient import TestClient


def test_create_valid_order(client: TestClient) -> None:
    """BE-01: Create a valid order returns 201 with status 'placed'."""
    response = client.post("/orders", json={"item": "Widget", "quantity": 3})

    assert response.status_code == 201
    data = response.json()
    assert isinstance(data["id"], int)
    assert data["item"] == "Widget"
    assert data["quantity"] == 3
    assert data["status"] == "placed"


def test_create_order_zero_quantity(client: TestClient) -> None:
    """BE-02: Quantity 0 returns 422 using the shared error shape."""
    response = client.post("/orders", json={"item": "Widget", "quantity": 0})

    assert response.status_code == 422
    data = response.json()
    assert "error" in data
    assert data["error"]["code"] == "VALIDATION_ERROR"
    assert isinstance(data["error"]["message"], str)
