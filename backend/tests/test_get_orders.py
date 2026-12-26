from fastapi.testclient import TestClient


def test_list_orders(client: TestClient) -> None:
    """GET /orders returns all orders in id order."""
    empty = client.get("/orders")
    assert empty.status_code == 200
    assert empty.json() == []

    first = client.post("/orders", json={"item": "Pen", "quantity": 2}).json()
    second = client.post("/orders", json={"item": "Notebook", "quantity": 1}).json()

    response = client.get("/orders")
    assert response.status_code == 200
    assert response.json() == [first, second]


def test_get_existing_order(client: TestClient) -> None:
    """BE-03: Get an existing order returns 200."""
    created = client.post("/orders", json={"item": "Keyboard", "quantity": 1}).json()

    response = client.get(f"/orders/{created['id']}")
    assert response.status_code == 200
    assert response.json() == created


def test_get_unknown_order(client: TestClient) -> None:
    """BE-04: Get an unknown order returns 404 with the shared error shape."""
    response = client.get("/orders/999")
    assert response.status_code == 404
    data = response.json()
    assert data["error"]["code"] == "HTTP_404"
    assert "999" in data["error"]["message"]
