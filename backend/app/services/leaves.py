from datetime import UTC, datetime

from sqlalchemy import extract, select
from sqlalchemy.orm import Session

from app.models import (
    Employee,
    LeaveBalance,
    LeaveRequest,
    LeaveStatus,
    LeaveType,
)
from app.schemas import LeaveBalanceUpsert, LeaveRequestCreate, LeaveTypeCreate


class LeaveConflictError(Exception):
    """Raised when a leave operation violates balance, overlap, or status rules."""


class LeaveNotFoundError(Exception):
    """Raised when a referenced leave resource does not exist."""


class LeavePermissionError(Exception):
    """Raised when an HR user tries to approve/reject their own request."""


def list_leave_types(db: Session) -> list[LeaveType]:
    return list(db.scalars(select(LeaveType).order_by(LeaveType.name)).all())


def create_leave_type(db: Session, payload: LeaveTypeCreate) -> LeaveType:
    existing = db.scalar(select(LeaveType).where(LeaveType.name == payload.name))
    if existing is not None:
        raise LeaveConflictError(f"Leave type '{payload.name}' already exists")
    leave_type = LeaveType(name=payload.name, is_paid=payload.is_paid)
    db.add(leave_type)
    db.commit()
    db.refresh(leave_type)
    return leave_type


def get_balances(db: Session, employee_id: int) -> list[LeaveBalance]:
    if db.get(Employee, employee_id) is None:
        raise LeaveNotFoundError(f"Employee {employee_id} not found")
    return list(
        db.scalars(
            select(LeaveBalance)
            .where(LeaveBalance.employee_id == employee_id)
            .order_by(LeaveBalance.year.desc())
        ).all()
    )


def get_balance_for_year(
    db: Session, employee_id: int, year: int
) -> LeaveBalance | None:
    return db.scalar(
        select(LeaveBalance).where(
            LeaveBalance.employee_id == employee_id,
            LeaveBalance.year == year,
        )
    )


def upsert_balance(
    db: Session, employee_id: int, year: int, payload: LeaveBalanceUpsert
) -> LeaveBalance:
    if db.get(Employee, employee_id) is None:
        raise LeaveNotFoundError(f"Employee {employee_id} not found")
    balance = get_balance_for_year(db, employee_id, year)
    if balance is None:
        balance = LeaveBalance(
            employee_id=employee_id,
            year=year,
            total_days=payload.total_days,
            used_days=0,
        )
        db.add(balance)
    else:
        if payload.total_days < balance.used_days:
            raise LeaveConflictError(
                f"total_days ({payload.total_days}) cannot be less than used_days ({balance.used_days})"
            )
        balance.total_days = payload.total_days
    db.commit()
    db.refresh(balance)
    return balance


def rollover_balances(
    db: Session, year: int, total_days: int
) -> tuple[int, int]:
    """Create annual leave balance rows for all active employees missing one."""
    active_ids = list(
        db.scalars(select(Employee.id).where(Employee.is_active.is_(True))).all()
    )
    existing_ids = set(
        db.scalars(
            select(LeaveBalance.employee_id).where(LeaveBalance.year == year)
        ).all()
    )
    created = 0
    skipped = 0
    for emp_id in active_ids:
        if emp_id in existing_ids:
            skipped += 1
            continue
        db.add(
            LeaveBalance(
                employee_id=emp_id,
                year=year,
                total_days=total_days,
                used_days=0,
            )
        )
        created += 1
    db.commit()
    return created, skipped


def _has_overlap(db: Session, employee_id: int, payload: LeaveRequestCreate) -> bool:
    overlapping = db.scalar(
        select(LeaveRequest.id)
        .where(
            LeaveRequest.employee_id == employee_id,
            LeaveRequest.status.in_([LeaveStatus.PENDING, LeaveStatus.APPROVED]),
            LeaveRequest.start_date <= payload.end_date,
            LeaveRequest.end_date >= payload.start_date,
        )
        .limit(1)
    )
    return overlapping is not None


def submit_leave_request(
    db: Session, employee_id: int, payload: LeaveRequestCreate
) -> LeaveRequest:
    leave_type = db.get(LeaveType, payload.leave_type_id)
    if leave_type is None:
        raise LeaveNotFoundError(f"Leave type {payload.leave_type_id} not found")
    if _has_overlap(db, employee_id, payload):
        raise LeaveConflictError("Leave dates overlap with an existing request")

    days_requested = (payload.end_date - payload.start_date).days + 1
    if leave_type.is_paid:
        balance = get_balance_for_year(db, employee_id, payload.start_date.year)
        if balance is None or days_requested > balance.remaining_days:
            remaining = 0 if balance is None else balance.remaining_days
            raise LeaveConflictError(
                f"Insufficient leave balance: requested {days_requested}, remaining {remaining}"
            )

    request = LeaveRequest(
        employee_id=employee_id,
        leave_type_id=leave_type.id,
        start_date=payload.start_date,
        end_date=payload.end_date,
        days_requested=days_requested,
        reason=payload.reason,
        status=LeaveStatus.PENDING,
    )
    db.add(request)
    db.commit()
    db.refresh(request)
    return request


def list_leave_requests(
    db: Session,
    *,
    employee_id: int | None = None,
    status: LeaveStatus | None = None,
    year: int | None = None,
) -> list[LeaveRequest]:
    stmt = select(LeaveRequest).order_by(LeaveRequest.id.desc())
    if employee_id is not None:
        stmt = stmt.where(LeaveRequest.employee_id == employee_id)
    if status is not None:
        stmt = stmt.where(LeaveRequest.status == status)
    if year is not None:
        stmt = stmt.where(extract("year", LeaveRequest.start_date) == year)
    return list(db.scalars(stmt).all())


def get_leave_request(db: Session, leave_id: int) -> LeaveRequest | None:
    return db.get(LeaveRequest, leave_id)


def approve_leave_request(
    db: Session, leave_id: int, reviewer: Employee, review_note: str | None = None
) -> LeaveRequest:
    request = db.get(LeaveRequest, leave_id)
    if request is None:
        raise LeaveNotFoundError(f"Leave request {leave_id} not found")
    if request.employee_id == reviewer.id:
        raise LeavePermissionError("HR cannot approve their own leave request")
    if request.status != LeaveStatus.PENDING:
        raise LeaveConflictError(
            f"Only pending requests can be approved (current: {request.status.value})"
        )

    leave_type = db.get(LeaveType, request.leave_type_id)
    if leave_type is not None and leave_type.is_paid:
        balance = get_balance_for_year(db, request.employee_id, request.start_date.year)
        if balance is None or request.days_requested > balance.remaining_days:
            remaining = 0 if balance is None else balance.remaining_days
            raise LeaveConflictError(
                f"Insufficient leave balance: requested {request.days_requested}, remaining {remaining}"
            )
        balance.used_days += request.days_requested

    request.status = LeaveStatus.APPROVED
    request.reviewed_by = reviewer.id
    request.reviewed_at = datetime.now(UTC)
    request.review_note = review_note
    db.commit()
    db.refresh(request)
    return request


def reject_leave_request(
    db: Session, leave_id: int, reviewer: Employee, review_note: str | None = None
) -> LeaveRequest:
    request = db.get(LeaveRequest, leave_id)
    if request is None:
        raise LeaveNotFoundError(f"Leave request {leave_id} not found")
    if request.employee_id == reviewer.id:
        raise LeavePermissionError("HR cannot reject their own leave request")
    if request.status != LeaveStatus.PENDING:
        raise LeaveConflictError(
            f"Only pending requests can be rejected (current: {request.status.value})"
        )

    request.status = LeaveStatus.REJECTED
    request.reviewed_by = reviewer.id
    request.reviewed_at = datetime.now(UTC)
    request.review_note = review_note
    db.commit()
    db.refresh(request)
    return request


def cancel_leave_request(db: Session, leave_id: int) -> LeaveRequest:
    request = db.get(LeaveRequest, leave_id)
    if request is None:
        raise LeaveNotFoundError(f"Leave request {leave_id} not found")
    if request.status not in (LeaveStatus.PENDING, LeaveStatus.APPROVED):
        raise LeaveConflictError(
            f"Cannot cancel request in status '{request.status.value}'"
        )

    if request.status == LeaveStatus.APPROVED:
        leave_type = db.get(LeaveType, request.leave_type_id)
        if leave_type is not None and leave_type.is_paid:
            balance = get_balance_for_year(
                db, request.employee_id, request.start_date.year
            )
            if balance is not None:
                balance.used_days = max(0, balance.used_days - request.days_requested)

    request.status = LeaveStatus.CANCELLED
    db.commit()
    db.refresh(request)
    return request
