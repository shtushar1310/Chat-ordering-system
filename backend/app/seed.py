import os
from datetime import date

from sqlalchemy import select

from app.db import SessionLocal, engine
from app.models import Base, Department, Employee, EmployeeRole, LeaveBalance, LeaveType
from app.security import hash_password

DEFAULT_LEAVE_TYPES = [
    ("Casual", True),
    ("Sick", True),
    ("Earned", True),
    ("Unpaid", False),
]


def seed() -> None:
    """Create tables, default leave types, HR department, and initial HR admin."""
    Base.metadata.create_all(bind=engine)
    hr_email = os.getenv("SEED_HR_EMAIL", "hr@company.local")
    hr_password = os.getenv("SEED_HR_PASSWORD", "ChangeMe123!")
    hr_name = os.getenv("SEED_HR_NAME", "HR Admin")

    with SessionLocal() as db:
        for name, is_paid in DEFAULT_LEAVE_TYPES:
            if db.scalar(select(LeaveType).where(LeaveType.name == name)) is None:
                db.add(LeaveType(name=name, is_paid=is_paid))

        dept = db.scalar(select(Department).where(Department.name == "Human Resources"))
        if dept is None:
            dept = Department(name="Human Resources", description="People and HR operations")
            db.add(dept)
            db.flush()

        hr = db.scalar(select(Employee).where(Employee.email == hr_email))
        if hr is None:
            hr = Employee(
                employee_code="HR-001",
                full_name=hr_name,
                email=hr_email,
                password_hash=hash_password(hr_password),
                role=EmployeeRole.HR,
                department_id=dept.id,
                hired_on=date.today(),
                is_active=True,
            )
            db.add(hr)
            db.flush()
            db.add(
                LeaveBalance(
                    employee_id=hr.id,
                    year=date.today().year,
                    total_days=24,
                    used_days=0,
                )
            )
        db.commit()
    print(f"Seed complete. HR login: {hr_email}")


if __name__ == "__main__":
    seed()
