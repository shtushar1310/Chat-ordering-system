from datetime import date

from fastapi.testclient import TestClient


def test_paid_leave_approve_and_cancel_updates_overall_balance(
    client: TestClient, seed_data
) -> None:
    year = seed_data["year"]
    emp_id = seed_data["employee"].id

    create = client.post(
        "/leaves",
        json={
            "leave_type_id": seed_data["paid_type"].id,
            "start_date": date(year, 5, 10).isoformat(),
            "end_date": date(year, 5, 12).isoformat(),
            "reason": "Family trip",
        },
        headers=seed_data["emp_headers"],
    )
    assert create.status_code == 201
    leave_id = create.json()["id"]
    assert create.json()["days_requested"] == 3
    assert create.json()["status"] == "pending"

    # Balance is not deducted until HR approves
    bal = client.get(
        f"/employees/{emp_id}/balances", headers=seed_data["emp_headers"]
    ).json()[0]
    assert bal["used_days"] == 0

    # Non-HR cannot approve
    denied = client.post(
        f"/leaves/{leave_id}/approve", headers=seed_data["emp_headers"]
    )
    assert denied.status_code == 403

    # HR approves -> deducts 3 days from overall balance
    approved = client.post(
        f"/leaves/{leave_id}/approve",
        json={"review_note": "Approved"},
        headers=seed_data["hr_headers"],
    )
    assert approved.status_code == 200
    assert approved.json()["status"] == "approved"

    bal_after = client.get(
        f"/employees/{emp_id}/balances", headers=seed_data["emp_headers"]
    ).json()[0]
    assert bal_after["used_days"] == 3
    assert bal_after["remaining_days"] == 7

    # Cancel approved leave -> restores 3 days
    cancelled = client.post(
        f"/leaves/{leave_id}/cancel", headers=seed_data["emp_headers"]
    )
    assert cancelled.status_code == 200
    assert cancelled.json()["status"] == "cancelled"

    bal_restored = client.get(
        f"/employees/{emp_id}/balances", headers=seed_data["emp_headers"]
    ).json()[0]
    assert bal_restored["used_days"] == 0
    assert bal_restored["remaining_days"] == 10


def test_unpaid_leave_does_not_deduct_balance(client: TestClient, seed_data) -> None:
    year = seed_data["year"]
    emp_id = seed_data["employee"].id

    create = client.post(
        "/leaves",
        json={
            "leave_type_id": seed_data["unpaid_type"].id,
            "start_date": date(year, 6, 1).isoformat(),
            "end_date": date(year, 6, 5).isoformat(),
        },
        headers=seed_data["emp_headers"],
    )
    assert create.status_code == 201
    leave_id = create.json()["id"]

    approved = client.post(
        f"/leaves/{leave_id}/approve", headers=seed_data["hr_headers"]
    )
    assert approved.status_code == 200

    bal = client.get(
        f"/employees/{emp_id}/balances", headers=seed_data["emp_headers"]
    ).json()[0]
    assert bal["used_days"] == 0


def test_overlapping_leave_rejected(client: TestClient, seed_data) -> None:
    year = seed_data["year"]
    first = client.post(
        "/leaves",
        json={
            "leave_type_id": seed_data["paid_type"].id,
            "start_date": date(year, 7, 1).isoformat(),
            "end_date": date(year, 7, 3).isoformat(),
        },
        headers=seed_data["emp_headers"],
    )
    assert first.status_code == 201

    overlap = client.post(
        "/leaves",
        json={
            "leave_type_id": seed_data["paid_type"].id,
            "start_date": date(year, 7, 2).isoformat(),
            "end_date": date(year, 7, 4).isoformat(),
        },
        headers=seed_data["emp_headers"],
    )
    assert overlap.status_code == 409


def test_hr_cannot_approve_own_leave(client: TestClient, seed_data) -> None:
    year = seed_data["year"]
    create = client.post(
        "/leaves",
        json={
            "leave_type_id": seed_data["paid_type"].id,
            "start_date": date(year, 8, 1).isoformat(),
            "end_date": date(year, 8, 2).isoformat(),
        },
        headers=seed_data["hr_headers"],
    )
    assert create.status_code == 201
    leave_id = create.json()["id"]

    self_approve = client.post(
        f"/leaves/{leave_id}/approve", headers=seed_data["hr_headers"]
    )
    assert self_approve.status_code == 403


def test_cross_year_leave_rejected(client: TestClient, seed_data) -> None:
    year = seed_data["year"]
    resp = client.post(
        "/leaves",
        json={
            "leave_type_id": seed_data["paid_type"].id,
            "start_date": date(year, 12, 30).isoformat(),
            "end_date": date(year + 1, 1, 2).isoformat(),
        },
        headers=seed_data["emp_headers"],
    )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "VALIDATION_ERROR"
