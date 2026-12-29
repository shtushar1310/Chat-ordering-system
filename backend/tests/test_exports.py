from datetime import date
from io import BytesIO

from fastapi.testclient import TestClient
from openpyxl import load_workbook


def test_hr_can_export_employees_excel(client: TestClient, seed_data) -> None:
    year = seed_data["year"]
    resp = client.get(
        f"/exports/employees?year={year}", headers=seed_data["hr_headers"]
    )
    assert resp.status_code == 200
    assert "spreadsheetml.sheet" in resp.headers["content-type"]

    workbook = load_workbook(BytesIO(resp.content))
    sheet = workbook.active
    rows = list(sheet.iter_rows(values_only=True))
    assert rows[0][0] == "Employee Code"
    assert len(rows) == 3  # header + HR + employee


def test_hr_can_export_leaves_excel(client: TestClient, seed_data) -> None:
    year = seed_data["year"]
    client.post(
        "/leaves",
        json={
            "leave_type_id": seed_data["paid_type"].id,
            "start_date": date(year, 9, 1).isoformat(),
            "end_date": date(year, 9, 2).isoformat(),
            "reason": "Checkup",
        },
        headers=seed_data["emp_headers"],
    )

    resp = client.get(
        f"/exports/leaves?year={year}&status=pending",
        headers=seed_data["hr_headers"],
    )
    assert resp.status_code == 200
    workbook = load_workbook(BytesIO(resp.content))
    sheet = workbook.active
    rows = list(sheet.iter_rows(values_only=True))
    assert rows[0][0] == "Request ID"
    assert len(rows) == 2  # header + 1 pending leave


def test_employee_cannot_export_excel(client: TestClient, seed_data) -> None:
    assert (
        client.get("/exports/employees", headers=seed_data["emp_headers"]).status_code
        == 403
    )
    assert (
        client.get("/exports/leaves", headers=seed_data["emp_headers"]).status_code
        == 403
    )
