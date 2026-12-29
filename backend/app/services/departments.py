from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import Department, Employee
from app.schemas import DepartmentCreate, DepartmentUpdate


class DepartmentConflictError(Exception):
    """Raised when a department operation violates uniqueness or FK constraints."""


def list_departments(db: Session) -> list[Department]:
    return list(db.scalars(select(Department).order_by(Department.name)).all())


def get_department(db: Session, department_id: int) -> Department | None:
    return db.get(Department, department_id)


def create_department(db: Session, payload: DepartmentCreate) -> Department:
    existing = db.scalar(select(Department).where(Department.name == payload.name))
    if existing is not None:
        raise DepartmentConflictError(f"Department '{payload.name}' already exists")
    department = Department(name=payload.name, description=payload.description)
    db.add(department)
    db.commit()
    db.refresh(department)
    return department


def update_department(
    db: Session, department_id: int, payload: DepartmentUpdate
) -> Department | None:
    department = db.get(Department, department_id)
    if department is None:
        return None
    if payload.name is not None and payload.name != department.name:
        existing = db.scalar(select(Department).where(Department.name == payload.name))
        if existing is not None:
            raise DepartmentConflictError(f"Department '{payload.name}' already exists")
        department.name = payload.name
    if payload.description is not None:
        department.description = payload.description
    db.commit()
    db.refresh(department)
    return department


def delete_department(db: Session, department_id: int) -> bool:
    department = db.get(Department, department_id)
    if department is None:
        return False
    has_employees = db.scalar(
        select(Employee.id).where(Employee.department_id == department_id).limit(1)
    )
    if has_employees is not None:
        raise DepartmentConflictError(
            "Cannot delete department while employees are assigned to it"
        )
    db.delete(department)
    db.commit()
    return True
