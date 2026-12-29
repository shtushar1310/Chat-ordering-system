from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Employee, EmployeeRole, LeaveRequest, LeaveStatus, LeaveType
from app.schemas import (
    LeaveRequestCreate,
    LeaveRequestRead,
    LeaveReviewAction,
    LeaveTypeCreate,
    LeaveTypeRead,
)
from app.security import get_current_employee, require_hr
from app.services import leaves as leave_service

router = APIRouter(tags=["leaves"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentEmployee = Annotated[Employee, Depends(get_current_employee)]
HrEmployee = Annotated[Employee, Depends(require_hr)]


@router.get("/leave-types", response_model=list[LeaveTypeRead])
def list_leave_types(_user: CurrentEmployee, db: DbSession) -> list[LeaveType]:
    return leave_service.list_leave_types(db)


@router.post("/leave-types", response_model=LeaveTypeRead, status_code=status.HTTP_201_CREATED)
def create_leave_type(
    payload: LeaveTypeCreate, _hr: HrEmployee, db: DbSession
) -> LeaveType:
    try:
        return leave_service.create_leave_type(db, payload)
    except leave_service.LeaveConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/leaves", response_model=LeaveRequestRead, status_code=status.HTTP_201_CREATED)
def submit_leave(
    payload: LeaveRequestCreate, current_employee: CurrentEmployee, db: DbSession
) -> LeaveRequest:
    try:
        return leave_service.submit_leave_request(db, current_employee.id, payload)
    except leave_service.LeaveNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except leave_service.LeaveConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.get("/leaves/me", response_model=list[LeaveRequestRead])
def list_my_leaves(
    current_employee: CurrentEmployee,
    db: DbSession,
    status_filter: Annotated[LeaveStatus | None, Query(alias="status")] = None,
    year: Annotated[int | None, Query()] = None,
) -> list[LeaveRequest]:
    return leave_service.list_leave_requests(
        db, employee_id=current_employee.id, status=status_filter, year=year
    )


@router.get("/leaves", response_model=list[LeaveRequestRead])
def list_all_leaves(
    _hr: HrEmployee,
    db: DbSession,
    status_filter: Annotated[LeaveStatus | None, Query(alias="status")] = None,
    employee_id: Annotated[int | None, Query()] = None,
    year: Annotated[int | None, Query()] = None,
) -> list[LeaveRequest]:
    return leave_service.list_leave_requests(
        db, employee_id=employee_id, status=status_filter, year=year
    )


@router.get("/leaves/{leave_id}", response_model=LeaveRequestRead)
def get_leave(
    leave_id: int, current_employee: CurrentEmployee, db: DbSession
) -> LeaveRequest:
    request = leave_service.get_leave_request(db, leave_id)
    if request is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Leave request {leave_id} not found",
        )
    if current_employee.role != EmployeeRole.HR and request.employee_id != current_employee.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only view your own leave requests",
        )
    return request


@router.post("/leaves/{leave_id}/approve", response_model=LeaveRequestRead)
def approve_leave(
    leave_id: int,
    hr_employee: HrEmployee,
    db: DbSession,
    payload: LeaveReviewAction | None = None,
) -> LeaveRequest:
    note = payload.review_note if payload else None
    try:
        return leave_service.approve_leave_request(db, leave_id, hr_employee, note)
    except leave_service.LeaveNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except leave_service.LeavePermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except leave_service.LeaveConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/leaves/{leave_id}/reject", response_model=LeaveRequestRead)
def reject_leave(
    leave_id: int,
    hr_employee: HrEmployee,
    db: DbSession,
    payload: LeaveReviewAction | None = None,
) -> LeaveRequest:
    note = payload.review_note if payload else None
    try:
        return leave_service.reject_leave_request(db, leave_id, hr_employee, note)
    except leave_service.LeaveNotFoundError as exc:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=str(exc)) from exc
    except leave_service.LeavePermissionError as exc:
        raise HTTPException(status_code=status.HTTP_403_FORBIDDEN, detail=str(exc)) from exc
    except leave_service.LeaveConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc


@router.post("/leaves/{leave_id}/cancel", response_model=LeaveRequestRead)
def cancel_leave(
    leave_id: int, current_employee: CurrentEmployee, db: DbSession
) -> LeaveRequest:
    existing = leave_service.get_leave_request(db, leave_id)
    if existing is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"Leave request {leave_id} not found",
        )
    if current_employee.role != EmployeeRole.HR and existing.employee_id != current_employee.id:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="You can only cancel your own leave requests",
        )
    try:
        return leave_service.cancel_leave_request(db, leave_id)
    except leave_service.LeaveConflictError as exc:
        raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail=str(exc)) from exc
