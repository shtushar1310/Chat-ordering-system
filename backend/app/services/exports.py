from io import BytesIO

from openpyxl import Workbook
from sqlalchemy import extract, select
from sqlalchemy.orm import Session, joinedload

from app.models import Employee, LeaveBalance, LeaveRequest, LeaveStatus


def build_employees_workbook(db: Session, year: int) -> BytesIO:
    """Build an .xlsx workbook listing employees and their overall leave balance."""
    employees = list(
        db.scalars(
            select(Employee)
            .options(joinedload(Employee.department))
            .order_by(Employee.id)
        ).all()
    )
    balances = {
        b.employee_id: b
        for b in db.scalars(select(LeaveBalance).where(LeaveBalance.year == year)).all()
    }
    employee_names = {e.id: e.full_name for e in employees}

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = f"Employees {year}"
    sheet.append(
        [
            "Employee Code",
            "Full Name",
            "Email",
            "Role",
            "Department",
            "Manager",
            "Active",
            "Hired On",
            "Total Days",
            "Used Days",
            "Remaining Days",
        ]
    )

    for emp in employees:
        balance = balances.get(emp.id)
        total = balance.total_days if balance else 0
        used = balance.used_days if balance else 0
        sheet.append(
            [
                emp.employee_code,
                emp.full_name,
                emp.email,
                emp.role.value,
                emp.department.name if emp.department else "",
                employee_names.get(emp.manager_id, "") if emp.manager_id else "",
                "Yes" if emp.is_active else "No",
                emp.hired_on.isoformat(),
                total,
                used,
                total - used,
            ]
        )

    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    return buffer


def build_leaves_workbook(
    db: Session,
    year: int | None = None,
    status: LeaveStatus | None = None,
) -> BytesIO:
    """Build an .xlsx workbook listing leave requests filtered by year and status."""
    stmt = (
        select(LeaveRequest)
        .options(
            joinedload(LeaveRequest.employee).joinedload(Employee.department),
            joinedload(LeaveRequest.leave_type),
            joinedload(LeaveRequest.reviewer),
        )
        .order_by(LeaveRequest.id)
    )
    if year is not None:
        stmt = stmt.where(extract("year", LeaveRequest.start_date) == year)
    if status is not None:
        stmt = stmt.where(LeaveRequest.status == status)
    requests = list(db.scalars(stmt).all())

    workbook = Workbook()
    sheet = workbook.active
    sheet.title = f"Leaves {year}" if year else "Leaves"
    sheet.append(
        [
            "Request ID",
            "Employee Code",
            "Employee Name",
            "Department",
            "Leave Type",
            "Paid",
            "Start Date",
            "End Date",
            "Days Requested",
            "Status",
            "Reviewer",
            "Reviewed At",
            "Review Note",
        ]
    )

    for req in requests:
        sheet.append(
            [
                req.id,
                req.employee.employee_code,
                req.employee.full_name,
                req.employee.department.name if req.employee.department else "",
                req.leave_type.name,
                "Yes" if req.leave_type.is_paid else "No",
                req.start_date.isoformat(),
                req.end_date.isoformat(),
                req.days_requested,
                req.status.value,
                req.reviewer.full_name if req.reviewer else "",
                req.reviewed_at.isoformat() if req.reviewed_at else "",
                req.review_note or "",
            ]
        )

    buffer = BytesIO()
    workbook.save(buffer)
    buffer.seek(0)
    return buffer
