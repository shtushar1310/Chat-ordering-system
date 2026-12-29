from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.models import EmployeeRole, LeaveStatus


# --- Departments ---
class DepartmentCreate(BaseModel):
    name: str = Field(min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=255)


class DepartmentUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=120)
    description: str | None = Field(default=None, max_length=255)


class DepartmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None


# --- Employees ---
class EmployeeCreate(BaseModel):
    employee_code: str = Field(min_length=1, max_length=40)
    full_name: str = Field(min_length=1, max_length=150)
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=6, max_length=128)
    role: EmployeeRole = EmployeeRole.EMPLOYEE
    department_id: int
    manager_id: int | None = None
    hired_on: date | None = None
    initial_leave_days: int | None = Field(default=None, ge=0)


class EmployeeUpdate(BaseModel):
    full_name: str | None = Field(default=None, min_length=1, max_length=150)
    role: EmployeeRole | None = None
    department_id: int | None = None
    manager_id: int | None = None
    is_active: bool | None = None


class EmployeeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_code: str
    full_name: str
    email: str
    role: EmployeeRole
    department_id: int
    manager_id: int | None
    is_active: bool
    hired_on: date
    created_at: datetime


# --- Auth ---
class LoginRequest(BaseModel):
    email: str = Field(min_length=3, max_length=255)
    password: str = Field(min_length=1)


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    employee: EmployeeRead


class ChangePasswordRequest(BaseModel):
    current_password: str = Field(min_length=1)
    new_password: str = Field(min_length=6, max_length=128)


class BalanceRolloverRequest(BaseModel):
    year: int = Field(ge=2000, le=2100)
    total_days: int = Field(ge=0)


class BalanceRolloverResponse(BaseModel):
    year: int
    created_count: int
    skipped_count: int


# --- Leave types & balances ---
class LeaveTypeCreate(BaseModel):
    name: str = Field(min_length=1, max_length=80)
    is_paid: bool = True


class LeaveTypeRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    is_paid: bool


class LeaveBalanceUpsert(BaseModel):
    total_days: int = Field(ge=0)


class LeaveBalanceRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    year: int
    total_days: int
    used_days: int
    remaining_days: int


class MeResponse(BaseModel):
    employee: EmployeeRead
    current_year_balance: LeaveBalanceRead | None


# --- Leave requests ---
class LeaveRequestCreate(BaseModel):
    leave_type_id: int
    start_date: date
    end_date: date
    reason: str | None = Field(default=None, max_length=500)

    @model_validator(mode="after")
    def validate_dates(self) -> "LeaveRequestCreate":
        if self.end_date < self.start_date:
            raise ValueError("end_date must be on or after start_date")
        if self.start_date.year != self.end_date.year:
            raise ValueError("Leave request cannot span multiple calendar years")
        return self


class LeaveReviewAction(BaseModel):
    review_note: str | None = Field(default=None, max_length=500)


class LeaveRequestRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    employee_id: int
    leave_type_id: int
    start_date: date
    end_date: date
    days_requested: int
    reason: str | None
    status: LeaveStatus
    reviewed_by: int | None
    reviewed_at: datetime | None
    review_note: str | None
    created_at: datetime
