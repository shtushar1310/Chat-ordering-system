from datetime import date

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import Session
from sqlalchemy.pool import StaticPool

from app.db import get_db
from app.main import app
from app.models import (
    Base,
    Department,
    Employee,
    EmployeeRole,
    LeaveBalance,
    LeaveType,
)
from app.security import create_access_token, hash_password


@pytest.fixture
def db_session():
    engine = create_engine(
        "sqlite://",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(engine)
    with Session(engine) as session:
        yield session


@pytest.fixture
def client(db_session: Session):
    def override():
        yield db_session

    app.dependency_overrides[get_db] = override
    yield TestClient(app)
    app.dependency_overrides.clear()


@pytest.fixture
def seed_data(db_session: Session):
    dept = Department(name="Engineering", description="Software team")
    db_session.add(dept)
    db_session.flush()

    hr = Employee(
        employee_code="HR-001",
        full_name="Hannah HR",
        email="hr@company.test",
        password_hash=hash_password("hrpass123"),
        role=EmployeeRole.HR,
        department_id=dept.id,
        hired_on=date(2025, 1, 10),
        is_active=True,
    )
    emp = Employee(
        employee_code="EMP-001",
        full_name="Alex Dev",
        email="alex@company.test",
        password_hash=hash_password("emppass123"),
        role=EmployeeRole.EMPLOYEE,
        department_id=dept.id,
        hired_on=date(2025, 3, 1),
        is_active=True,
    )
    db_session.add_all([hr, emp])
    db_session.flush()

    paid_type = LeaveType(name="Casual", is_paid=True)
    unpaid_type = LeaveType(name="Unpaid", is_paid=False)
    db_session.add_all([paid_type, unpaid_type])
    db_session.flush()

    year = date.today().year
    db_session.add_all(
        [
            LeaveBalance(employee_id=hr.id, year=year, total_days=20, used_days=0),
            LeaveBalance(employee_id=emp.id, year=year, total_days=10, used_days=0),
        ]
    )
    db_session.commit()

    return {
        "department": dept,
        "hr": hr,
        "employee": emp,
        "paid_type": paid_type,
        "unpaid_type": unpaid_type,
        "year": year,
        "hr_headers": {"Authorization": f"Bearer {create_access_token(hr)}"},
        "emp_headers": {"Authorization": f"Bearer {create_access_token(emp)}"},
    }
