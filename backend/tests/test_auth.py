from fastapi.testclient import TestClient


def test_login_success_and_me(client: TestClient, seed_data) -> None:
    response = client.post(
        "/auth/login",
        json={"email": "hr@company.test", "password": "hrpass123"},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["token_type"] == "bearer"
    assert body["employee"]["role"] == "hr"
    assert "password_hash" not in body["employee"]

    me = client.get(
        "/auth/me",
        headers={"Authorization": f"Bearer {body['access_token']}"},
    )
    assert me.status_code == 200
    assert me.json()["employee"]["email"] == "hr@company.test"
    assert me.json()["current_year_balance"]["remaining_days"] == 20


def test_login_wrong_password(client: TestClient, seed_data) -> None:
    response = client.post(
        "/auth/login",
        json={"email": "hr@company.test", "password": "wrong"},
    )
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "HTTP_401"


def test_protected_route_requires_token(client: TestClient) -> None:
    response = client.get("/employees")
    assert response.status_code == 401
    assert response.json()["error"]["code"] == "HTTP_401"
