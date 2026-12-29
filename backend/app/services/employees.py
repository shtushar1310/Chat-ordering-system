from datetime import date

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Department, Employee, EmployeeRole, LeaveBalance
from app.schemas import EmployeeCreate, EmployeeUpdate
from app.security import hash_password


class EmployeeConflictError(Exception):
    """Raised on duplicate email/code or invalid employee references."""


def list_employees(
    db: Session,
    *,
    department_id: int | None = None,
    is_active: bool | None = None,
    role: EmployeeRole | None = None,
) -> list[Employee]:
    stmt = select(Employee).order_by(Employee.id)
    if department_id is not None:
        stmt = stmt.where(Employee.department_id == department_id)
    if is_active is not None:
        stmt = stmt.where(Employee.is_active == is_active)
    if role is not None:
        stmt = stmt.where(Employee.role == role)
    return list(db.scalars(stmt).all())


def get_employee(db: Session, employee_id: int) -> Employee | None:
    return db.get(Employee, employee_id)


def get_employee_by_email(db: Session, email: str) -> Employee | None:
    return db.scalar(select(Employee).where(Employee.email == email))


def create_employee(db: Session, payload: EmployeeCreate) -> Employee:
    if db.get(Department, payload.department_id) is None:
        raise EmployeeConflictError(f"Department {payload.department_id} does not exist")
    if payload.manager_id is not None and db.get(Employee, payload.manager_id) is None:
        raise EmployeeConflictError(f"Manager {payload.manager_id} does not exist")
    if db.scalar(select(Employee.id).where(Employee.email == payload.email)) is not None:
        raise EmployeeConflictError(f"Email '{payload.email}' is already registered")
    if (
        db.scalar(
            select(Employee.id).where(Employee.employee_code == payload.employee_code)
        )
        is not None
    ):
        raise EmployeeConflictError(
            f"Employee code '{payload.employee_code}' is already registered"
        )

    hired_on = payload.hired_on or date.today()
    employee = Employee(
        employee_code=payload.employee_code,
        full_name=payload.full_name,
        email=payload.email,
        password_hash=hash_password(payload.password),
        role=payload.role,
        department_id=payload.department_id,
        manager_id=payload.manager_id,
        hired_on=hired_on,
        is_active=True,
    )
    db.add(employee)
    db.flush()

    if payload.initial_leave_days is not None:
        db.add(
            LeaveBalance(
                employee_id=employee.id,
                year=hired_on.year,
                total_days=payload.initial_leave_days,
                used_days=0,
            )
        )

    db.commit()
    db.refresh(employee)
    return employee


def update_employee(
    db: Session, employee_id: int, payload: EmployeeUpdate
) -> Employee | None:
    employee = db.get(Employee, employee_id)
    if employee is None:
        return None
    if payload.department_id is not None:
        if db.get(Department, payload.department_id) is None:
            raise EmployeeConflictError(
                f"Department {payload.department_id} does not exist"
            )
        employee.department_id = payload.department_id
    if payload.manager_id is not None:
        if payload.manager_id == employee_id:
            raise EmployeeConflictError("Employee cannot be their own manager")
        if db.get(Employee, payload.manager_id) is None:
            raise EmployeeConflictError(f"Manager {payload.manager_id} does not exist")
        employee.manager_id = payload.manager_id
    if payload.full_name is not None:
        employee.full_name = payload.full_name
    if payload.role is not None:
        employee.role = payload.role
    if payload.is_active is not None:
        employee.is_active = payload.is_active

    db.commit()
    db.refresh(employee)
    return employee


def deactivate_employee(db: Session, employee_id: int) -> Employee | None:
    employee = db.get(Employee, employee_id)
    if employee is None:
        return None
    employee.is_active = False
    db.commit()
    db.refresh(employee)
    return employee


def change_password(db: Session, employee: Employee, new_password: str) -> None:
    employee.password_hash = hash_password(new_password)
    db.commit()


def list_direct_reports(db: Session, manager_id: int) -> list[Employee]:
    return list(
        db.scalars(
            select(Employee)
            .where(Employee.manager_id == manager_id)
            .order_by(Employee.id)
        ).all()
    )
