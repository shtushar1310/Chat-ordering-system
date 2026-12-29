from fastapi.testclient import TestClient


def test_hr_can_create_department_and_employee(client: TestClient, seed_data) -> None:
    dept = client.post(
        "/departments",
        json={"name": "Design", "description": "Product design"},
        headers=seed_data["hr_headers"],
    )
    assert dept.status_code == 201
    dept_id = dept.json()["id"]

    created = client.post(
        "/employees",
        json={
            "employee_code": "EMP-002",
            "full_name": "Sam Designer",
            "email": "sam@company.test",
            "password": "password123",
            "role": "employee",
            "department_id": dept_id,
            "manager_id": seed_data["hr"].id,
            "initial_leave_days": 15,
        },
        headers=seed_data["hr_headers"],
    )
    assert created.status_code == 201
    emp_id = created.json()["id"]

    balances = client.get(
        f"/employees/{emp_id}/balances",
        headers=seed_data["hr_headers"],
    )
    assert balances.status_code == 200
    assert balances.json()[0]["total_days"] == 15
    assert balances.json()[0]["remaining_days"] == 15


def test_employee_cannot_manage_employees(client: TestClient, seed_data) -> None:
    list_resp = client.get("/employees", headers=seed_data["emp_headers"])
    assert list_resp.status_code == 403

    other_resp = client.get(
        f"/employees/{seed_data['hr'].id}",
        headers=seed_data["emp_headers"],
    )
    assert other_resp.status_code == 403

    self_resp = client.get(
        f"/employees/{seed_data['employee'].id}",
        headers=seed_data["emp_headers"],
    )
    assert self_resp.status_code == 200


def test_delete_department_with_employees_returns_409(
    client: TestClient, seed_data
) -> None:
    resp = client.delete(
        f"/departments/{seed_data['department'].id}",
        headers=seed_data["hr_headers"],
    )
    assert resp.status_code == 409


def test_hr_can_deactivate_employee(client: TestClient, seed_data) -> None:
    emp_id = seed_data["employee"].id
    resp = client.delete(f"/employees/{emp_id}", headers=seed_data["hr_headers"])
    assert resp.status_code == 200
    assert resp.json()["is_active"] is False
