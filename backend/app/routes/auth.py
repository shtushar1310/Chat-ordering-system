from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.db import get_db
from app.models import Employee
from app.schemas import ChangePasswordRequest, LoginRequest, MeResponse, TokenResponse
from app.security import create_access_token, get_current_employee, verify_password
from app.services import employees as employee_service
from app.services import leaves as leave_service

router = APIRouter(prefix="/auth", tags=["auth"])

DbSession = Annotated[Session, Depends(get_db)]
CurrentEmployee = Annotated[Employee, Depends(get_current_employee)]


@router.post("/login", response_model=TokenResponse)
def login(payload: LoginRequest, db: DbSession) -> TokenResponse:
    employee = employee_service.get_employee_by_email(db, payload.email)
    if (
        employee is None
        or not employee.is_active
        or not verify_password(payload.password, employee.password_hash)
    ):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
        )
    token = create_access_token(employee)
    return TokenResponse(access_token=token, employee=employee)


@router.get("/me", response_model=MeResponse)
def get_me(current_employee: CurrentEmployee, db: DbSession) -> MeResponse:
    balance = leave_service.get_balance_for_year(
        db, current_employee.id, date.today().year
    )
    return MeResponse(employee=current_employee, current_year_balance=balance)


@router.post("/change-password")
def change_password(
    payload: ChangePasswordRequest,
    current_employee: CurrentEmployee,
    db: DbSession,
) -> dict[str, str]:
    if not verify_password(payload.current_password, current_employee.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Current password is incorrect",
        )
    employee_service.change_password(db, current_employee, payload.new_password)
    return {"message": "Password updated successfully"}
