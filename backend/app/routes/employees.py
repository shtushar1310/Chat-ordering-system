from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Employee, EmployeeRole, LeaveBalance
from app.schemas import (
    BalanceRolloverRequest,
    BalanceRolloverResponse,
    EmployeeCreate,
    EmployeeRead,
    EmployeeUpdate,
    LeaveBalanceRead,
    LeaveBalanceUpsert,
)
from app.security import get_current_employee, require_hr
from app.services import employees as employee_service
from app.services import leaves as leave_service

router = APIRouter(prefix="/employees", tags=["employees"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentEmployee = Annotated[Employee, Depends(get_current_employee)]
HrEmployee = Annotated[Employee, Depends(require_hr)]


@router.get("", response_model=list[EmployeeRead])
def list_employees(
    _hr: HrEmployee,
    db: DbSession,
    department_id: Annotated[int | None, Query()] = None,
    is_active: Annotated[bool | None, Query()] = None,
    role: Annotated[EmployeeRole | None, Query()] = None,
) -> list[Employee]:
    return employee_service.list_employees(
        db, department_id=department_id, is_active=is_active, role=role
    )


@router.get("/{employee_id}", response_model=EmployeeRead)
def get_employee(
    employee_id: int, current_employee: CurrentEmployee, db: DbSession
) -> Employee:
    if current_employee.role != EmployeeRole.HR and current_employee.id != employee_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own employee record",
        )
    employee = employee_service.get_employee(db, employee_id)
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee {employee_id} not found",
        )
    return employee


@router.post("", response_model=EmployeeRead, status_code=status.HTTP_201_CREATED)
def create_employee(
    payload: EmployeeCreate, _hr: HrEmployee, db: DbSession
) -> Employee:
    try:
        return employee_service.create_employee(db, payload)
    except employee_service.EmployeeConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.patch("/{employee_id}", response_model=EmployeeRead)
def update_employee(
    employee_id: int,
    payload: EmployeeUpdate,
    _hr: HrEmployee,
    db: DbSession,
) -> Employee:
    try:
        employee = employee_service.update_employee(db, employee_id, payload)
    except employee_service.EmployeeConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee {employee_id} not found",
        )
    return employee


@router.delete("/{employee_id}", response_model=EmployeeRead)
def deactivate_employee(
    employee_id: int, _hr: HrEmployee, db: DbSession
) -> Employee:
    employee = employee_service.deactivate_employee(db, employee_id)
    if employee is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee {employee_id} not found",
        )
    return employee


@router.get("/{employee_id}/balances", response_model=list[LeaveBalanceRead])
def get_employee_balances(
    employee_id: int, current_employee: CurrentEmployee, db: DbSession
) -> list[LeaveBalance]:
    if current_employee.role != EmployeeRole.HR and current_employee.id != employee_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own leave balances",
        )
    try:
        return leave_service.get_balances(db, employee_id)
    except leave_service.LeaveNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc


@router.post("/balances/rollover", response_model=BalanceRolloverResponse)
def rollover_balances(
    payload: BalanceRolloverRequest,
    _hr: HrEmployee,
    db: DbSession,
) -> BalanceRolloverResponse:
    created, skipped = leave_service.rollover_balances(
        db, year=payload.year, total_days=payload.total_days
    )
    return BalanceRolloverResponse(
        year=payload.year, created_count=created, skipped_count=skipped
    )


@router.get("/{employee_id}/team", response_model=list[EmployeeRead])
def get_employee_team(
    employee_id: int, current_employee: CurrentEmployee, db: DbSession
) -> list[Employee]:
    if current_employee.role != EmployeeRole.HR and current_employee.id != employee_id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own team",
        )
    if employee_service.get_employee(db, employee_id) is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Employee {employee_id} not found",
        )
    return employee_service.list_direct_reports(db, employee_id)


@router.put("/{employee_id}/balances/{year}", response_model=LeaveBalanceRead)
def upsert_employee_balance(
    employee_id: int,
    year: int,
    payload: LeaveBalanceUpsert,
    _hr: HrEmployee,
    db: DbSession,
) -> LeaveBalance:
    try:
        return leave_service.upsert_balance(db, employee_id, year, payload)
    except leave_service.LeaveNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except leave_service.LeaveConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
