from fastapi.testclient import TestClient


def test_health_check(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}


def test_change_password_and_relogin(client: TestClient, seed_data) -> None:
    wrong = client.post(
        "/auth/change-password",
        json={"current_password": "nope", "new_password": "newpassword123"},
        headers=seed_data["emp_headers"],
    )
    assert wrong.status_code == 400

    ok = client.post(
        "/auth/change-password",
        json={"current_password": "emppass123", "new_password": "newpassword123"},
        headers=seed_data["emp_headers"],
    )
    assert ok.status_code == 200

    relogin = client.post(
        "/auth/login",
        json={"email": "alex@company.test", "password": "newpassword123"},
    )
    assert relogin.status_code == 200


def test_get_employee_team(client: TestClient, seed_data) -> None:
    emp_id = seed_data["employee"].id
    hr_id = seed_data["hr"].id
    assign = client.patch(
        f"/employees/{emp_id}",
        json={"manager_id": hr_id},
        headers=seed_data["hr_headers"],
    )
    assert assign.status_code == 200

    team = client.get(f"/employees/{hr_id}/team", headers=seed_data["hr_headers"])
    assert team.status_code == 200
    assert [m["id"] for m in team.json()] == [emp_id]

    forbidden = client.get(f"/employees/{hr_id}/team", headers=seed_data["emp_headers"])
    assert forbidden.status_code == 403


def test_balance_rollover_creates_missing_and_skips_existing(
    client: TestClient, seed_data
) -> None:
    next_year = seed_data["year"] + 1
    first = client.post(
        "/employees/balances/rollover",
        json={"year": next_year, "total_days": 22},
        headers=seed_data["hr_headers"],
    )
    assert first.status_code == 200
    assert first.json() == {"year": next_year, "created_count": 2, "skipped_count": 0}

    second = client.post(
        "/employees/balances/rollover",
        json={"year": next_year, "total_days": 22},
        headers=seed_data["hr_headers"],
    )
    assert second.status_code == 200
    assert second.json() == {"year": next_year, "created_count": 0, "skipped_count": 2}

    denied = client.post(
        "/employees/balances/rollover",
        json={"year": next_year + 1, "total_days": 20},
        headers=seed_data["emp_headers"],
    )
    assert denied.status_code == 403
