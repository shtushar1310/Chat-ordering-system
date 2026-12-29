from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Department, Employee
from app.schemas import DepartmentCreate, DepartmentRead, DepartmentUpdate
from app.security import get_current_employee, require_hr
from app.services import departments as dept_service

router = APIRouter(prefix="/departments", tags=["departments"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentEmployee = Annotated[Employee, Depends(get_current_employee)]
HrEmployee = Annotated[Employee, Depends(require_hr)]


@router.get("", response_model=list[DepartmentRead])
def list_departments(_user: CurrentEmployee, db: DbSession) -> list[Department]:
    return dept_service.list_departments(db)


@router.post("", response_model=DepartmentRead, status_code=status.HTTP_201_CREATED)
def create_department(
    payload: DepartmentCreate, _hr: HrEmployee, db: DbSession
) -> Department:
    try:
        return dept_service.create_department(db, payload)
    except dept_service.DepartmentConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.patch("/{department_id}", response_model=DepartmentRead)
def update_department(
    department_id: int,
    payload: DepartmentUpdate,
    _hr: HrEmployee,
    db: DbSession,
) -> Department:
    try:
        dept = dept_service.update_department(db, department_id, payload)
    except dept_service.DepartmentConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if dept is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Department {department_id} not found",
        )
    return dept


@router.delete("/{department_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_department(
    department_id: int, _hr: HrEmployee, db: DbSession
) -> Response:
    try:
        deleted = dept_service.delete_department(db, department_id)
    except dept_service.DepartmentConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if not deleted:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Department {department_id} not found",
        )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
